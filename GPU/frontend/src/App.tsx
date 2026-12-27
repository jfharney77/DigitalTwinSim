import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchHostLinks, fetchProfiles, simulate } from "./api";
import { AnatomyPage } from "./components/AnatomyPage";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { LivePage } from "./components/LivePage";
import { downloadSvgFrom } from "./svgExport";
import { DieView } from "./components/DieView";
import { MatrixPanels } from "./components/MatrixPanels";
import { SystolicPanel } from "./components/SystolicPanel";
import { Controls } from "./components/Controls";
import { Counters } from "./components/Counters";
import { Legend } from "./components/Legend";
import { TunerPanel } from "./components/TunerPanel";
import { BankStrip } from "./components/BankStrip";
import { SmStrip } from "./components/SmStrip";
import { PipelineStrip } from "./components/PipelineStrip";
import { OpPipeline } from "./components/OpPipeline";
import { FusedPanel } from "./components/FusedPanel";
import { AttentionBooks } from "./components/AttentionBooks";
import { SpecPanel } from "./components/SpecPanel";
import { ThermalStrip } from "./components/ThermalStrip";
import { DroopStrip } from "./components/DroopStrip";
import { MoePanel } from "./components/MoePanel";
import { NumericsPanel } from "./components/NumericsPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, useReducedMotion } from "@twinsim/twin-ui";
import { useLaneHeat } from "./laneHeat";
import type {
  AttentionMode,
  DType,
  Execution,
  GpuProfile,
  HostLinkEntry,
  LlmInfo,
  MlpInfo,
  MlpOp,
  SmemLayout,
  TileOrder,
  SimState,
  Summary,
  WorkloadKind,
  NumericsResponse,
  Workload,
} from "./types";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow load (pacing only)

function phaseLabel(
  s: SimState | null,
  kDepth: number,
  ops: MlpOp[] | null,
  doneLabel: string,
  linkLabel?: string | null,
): string {
  if (!s) return "idle — press Run";
  // MLP/LLM pointwise ops are one flash state; the op name is the whole story.
  if (ops && s.opIndex !== null && ops[s.opIndex]?.kind === "pointwise") {
    return s.opName ?? "pointwise op";
  }
  // DCI-044: the fused attention op names its blocks, not C-tiles.
  if (ops && s.opIndex !== null && ops[s.opIndex]?.kind === "fused") {
    const qb = `query block ${(s.tileRow ?? 0) + 1}`;
    if (s.phase === "load")
      return s.kTile == null
        ? `attention (fused) · loading Q for ${qb}`
        : `attention (fused) · loading K and V block ${s.kTile + 1} for ${qb}`;
    if (s.phase === "compute")
      return `attention (fused) · scores on chip, running max and sum updated · ${qb}, key block ${(s.kTile ?? 0) + 1}`;
    if (s.phase === "writeback")
      return `attention (fused) · writing O for ${qb}; S and P never left the chip`;
  }
  const op = s.opName ? `${s.opName} · ` : "";
  const die = s.gpu != null ? `GPU ${s.gpu} · ` : "";
  switch (s.phase) {
    case "idle":
      return "idle — press Run";
    case "load": {
      const tile = s.tileRow != null ? ` · C-tile (${s.tileRow},${s.tileCol}) k-tile ${s.kTile}` : "";
      return `${die}${op}loading tiles from HBM → shared mem${tile}`;
    }
    case "compute": {
      const tile = s.tileRow != null ? ` · C-tile (${s.tileRow},${s.tileCol})` : "";
      const pf = s.prefetching ? " · prefetching next tile" : "";
      return `${die}${op}MAC accumulate · k=${s.k}/${kDepth}${tile}${pf}`;
    }
    case "writeback": {
      const tile = s.tileRow != null ? ` · C-tile (${s.tileRow},${s.tileCol})` : "";
      return `${die}${op}results flushing out${tile}`;
    }
    case "upload":
      return "A and B crossing the host link into device memory · every lane waits";
    case "download":
      return "C crossing the host link back to the host · every lane waits";
    case "exchange":
      // spec_27: the seam left visible — each die all-gathers the other's
      // half of C over the link.
      return `all-gather C over ${linkLabel ?? "the die-to-die link"} — both dies stalled`;
    case "done":
      return doneLabel;
  }
}

type Page = "sim" | "anatomy" | "live";

export function App() {
  // Deep-linkable pages: /#anatomy (or /#anatomy/<dieId>) opens the
  // die-anatomy view directly; /#live opens the live CUDA view (spec_08).
  const [page, setPage] = useState<Page>(() =>
    window.location.hash.startsWith("#anatomy")
      ? "anatomy"
      : window.location.hash.startsWith("#live")
        ? "live"
        : "sim",
  );
  useEffect(() => {
    if (page === "anatomy" && !window.location.hash.startsWith("#anatomy")) {
      window.location.hash = "anatomy";
    } else if (page === "live" && !window.location.hash.startsWith("#live")) {
      window.location.hash = "live";
    } else if (page === "sim") {
      window.location.hash = "";
    }
    // Both pages use the light Dell skin; keep the body backdrop matching so
    // the dark gradient never bleeds through below the app grid.
    document.body.classList.add("dell-body");
  }, [page]);
  // spec_30: cross-navigation links (Controls' "see this die's anatomy",
  // tour-step buttons) change the hash directly — follow them. The effect
  // above only writes the hash when the page state itself changed, so the
  // two stay stable together.
  useEffect(() => {
    const onHash = () => {
      const h = window.location.hash;
      setPage(
        h.startsWith("#anatomy") ? "anatomy" : h.startsWith("#live") ? "live" : "sim",
      );
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  // Page titles follow the tab (spec_21 #10).
  useEffect(() => {
    const titles: Record<Page, string> = {
      sim: "GPU Die — Simulator",
      anatomy: "GPU Die — Anatomy",
      live: "GPU Die — Live CUDA",
    };
    document.title = titles[page];
  }, [page]);

  // Sim settings survive a reload (spec_21 #2). DCI-044: the #attention
  // deep link opens a fused prefill run on top of them (the hash itself is
  // cleared by the page effect above, as every sim hash is).
  const saved = (() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let stored: any = {};
    try {
      stored = JSON.parse(localStorage.getItem("twin.simSettings") ?? "{}");
    } catch {
      stored = {};
    }
    if (window.location.hash === "#attention")
      return { ...stored, kind: "llm_decode", prefill: true, attention: "fused",
        n: 4, tileSize: 2, steps: 1, execution: "cuda", gpus: 1, specK: 0 };
    // DCI-045: #speculative opens a speculative decode run the same way.
    if (window.location.hash === "#speculative")
      return { ...stored, kind: "llm_decode", prefill: false, attention: "unfused",
        n: 4, tileSize: 2, steps: 6, kvLen: 8, execution: "cuda", gpus: 1,
        specK: 4, draftNoise: 1 };
    // DCI-001: #thermal opens a long compute-bound matmul on the laptop die.
    if (window.location.hash === "#thermal")
      return { ...stored, kind: "matmul", n: 32, m: 0, k: 0, tileSize: 16,
        doubleBuffer: true, dtype: "fp32", execution: "cuda", gpus: 1,
        profileName: "RTX-4060-Laptop", thermal: true, thermalSeconds: 300,
        ambientC: null, l2Blocks: 0, smemLayout: "row", tileOrder: "row" };
    // TI-001: #host-link opens an H100 matmul whose operands start on the host.
    if (window.location.hash === "#host-link")
      return { ...stored, kind: "matmul", n: 8, m: 0, k: 0, tileSize: 4,
        doubleBuffer: false, dtype: "fp32", execution: "cuda", gpus: 1,
        profileName: "H100-SXM", thermal: false, l2Blocks: 0, smemLayout: "row",
        tileOrder: "row", operands: "host", reuseCount: 1 };
    // DCI-133: #wear opens the H100 thermal run priced in years of life.
    if (window.location.hash === "#wear")
      return { ...stored, kind: "matmul", n: 16, m: 0, k: 0, tileSize: 8,
        doubleBuffer: true, dtype: "fp32", execution: "cuda", gpus: 1,
        profileName: "H100-SXM", thermal: true, thermalSeconds: 300,
        ambientC: null, l2Blocks: 0, smemLayout: "row", tileOrder: "row", wear: true };
    // DCI-360: #systolic opens a tensor-path matmul whose one MMA step is a
    // 16 × 16 grid of multiply-add cells.
    if (window.location.hash === "#systolic")
      return { ...stored, kind: "matmul", n: 16, m: 0, k: 0, tileSize: 0,
        doubleBuffer: false, dtype: "fp16", execution: "tensor", gpus: 1,
        profileName: "H100-SXM", thermal: false, l2Blocks: 0, smemLayout: "row",
        tileOrder: "row", operands: "resident" };
    // DCI-388: #numerics opens a matmul big enough for a bf16 accumulator to
    // leave the exact sum (N = 16: 210 of 256 cells).
    if (window.location.hash === "#numerics")
      return { ...stored, kind: "matmul", n: 16, m: 0, k: 0, tileSize: 8,
        doubleBuffer: false, dtype: "bf16", execution: "cuda", gpus: 1,
        profileName: "H100-SXM", thermal: false, l2Blocks: 0, smemLayout: "row",
        tileOrder: "row", operands: "resident" };
    // DCI-208: #moe opens the mixture-of-experts layer on a linked die.
    if (window.location.hash === "#moe")
      return { ...stored, kind: "matmul", n: 8, m: 0, k: 0, tileSize: 4,
        doubleBuffer: false, dtype: "fp32", execution: "cuda", gpus: 1,
        profileName: "H100-SXM" };
    // DCI-118: #droop opens the H100 at the spec's teaching size with the
    // trace's own edges priced on its power-delivery ladder.
    if (window.location.hash === "#droop")
      return { ...stored, kind: "matmul", n: 8, m: 0, k: 0, tileSize: 4,
        doubleBuffer: false, dtype: "fp32", execution: "cuda", gpus: 1,
        profileName: "H100-SXM", pdnProfile: "H100-SXM" };
    return stored;
  })();
  // DCI-208: read once, before the page effect clears the hash.
  const [moeLink] = useState(() => window.location.hash === "#moe");
  // DCI-388: the rounded replay of this trace, or null when it is off.
  const [numericsLink] = useState(() => window.location.hash === "#numerics");
  const [numerics, setNumerics] = useState<NumericsResponse | null>(null);
  const [profiles, setProfiles] = useState<GpuProfile[]>([]);
  const [profile, setProfile] = useState<GpuProfile | null>(null);
  const [n, setN] = useState<number>(saved.n ?? 4);
  // spec_22: 0 = "= N" (square). Sent as M/K; the backend echoes resolved dims.
  const [mDim, setMDim] = useState<number>(saved.m ?? 0);
  const [kDim, setKDim] = useState<number>(saved.k ?? 0);
  const [kind, setKind] = useState<WorkloadKind>(saved.kind ?? "matmul");
  const [steps, setSteps] = useState<number>(saved.steps ?? 1);
  const [mlp, setMlp] = useState<MlpInfo | null>(null);
  // spec_26: LLM decode — starting KV-cache length and the prefill contrast.
  const [kvLen, setKvLen] = useState<number>(saved.kvLen ?? 8);
  const [prefill, setPrefill] = useState<boolean>(saved.prefill ?? false);
  // DCI-044: "unfused" keeps every earlier trace; "fused" is one blocked op.
  const [attention, setAttention] = useState<AttentionMode>(
    saved.attention ?? "unfused",
  );
  // DCI-045: draft length (0 = off) and the draft's weight noise.
  const [specK, setSpecK] = useState<number>(saved.specK ?? 0);
  const [draftNoise, setDraftNoise] = useState<number>(saved.draftNoise ?? 1);
  // DCI-001: the long run's temperature (matmul, one die).
  const [thermal, setThermal] = useState<boolean>(saved.thermal ?? false);
  const [thermalSeconds, setThermalSeconds] = useState<number>(saved.thermalSeconds ?? 300);
  const [ambientC, setAmbientC] = useState<number | null>(saved.ambientC ?? null);
  // DCI-118: the profile whose trace edges the reader asked to price (null =
  // off). Keyed by name so switching to a die without a ladder turns it off.
  const [pdnProfile, setPdnProfile] = useState<string | null>(saved.pdnProfile ?? null);
  // DCI-133: price the thermal run in years of silicon life.
  const [wear, setWear] = useState<boolean>(saved.wear ?? false);
  // TI-001: where A and B start, and how many multiplies share one B.
  const [operandsAt, setOperandsAt] = useState<"resident" | "host">(
    saved.operands ?? "resident",
  );
  const [reuseCount, setReuseCount] = useState<number>(saved.reuseCount ?? 1);
  const [hostLinks, setHostLinks] = useState<HostLinkEntry[]>([]);
  useEffect(() => {
    fetchHostLinks().then(setHostLinks).catch((e) => setError(String(e)));
  }, []);
  const speculating =
    kind === "llm_decode" && !prefill && attention === "unfused" && specK > 0;
  const [llm, setLlm] = useState<LlmInfo | null>(null);
  const [tileSize, setTileSize] = useState<number>(saved.tileSize ?? 2);
  const [dtype, setDtype] = useState<DType>(saved.dtype ?? "fp32");
  // spec_23: execution path; "cuda" default keeps every old trace unchanged.
  const [execution, setExecution] = useState<Execution>(
    saved.execution ?? "cuda",
  );
  const [doubleBuffer, setDoubleBuffer] = useState<boolean>(
    saved.doubleBuffer ?? false,
  );
  // spec_24: threads per block; 0 = derived (one tile = one block).
  const [blockSize, setBlockSize] = useState<number>(saved.blockSize ?? 0);
  // spec_27: 1 or 2 GPUs; 2 splits C's rows across two dies over the link.
  const [gpus, setGpus] = useState<number>(saved.gpus ?? 1);
  // DCI-029: illustrative L2 capacity in blocks (0 = none) and tile order.
  const [l2Blocks, setL2Blocks] = useState<number>(saved.l2Blocks ?? 0);
  const [tileOrder, setTileOrder] = useState<TileOrder>(saved.tileOrder ?? "row");
  const [groupRows, setGroupRows] = useState<number>(saved.groupRows ?? 2);
  // DCI-040: "" = off; otherwise the schedule for mlp_step on two dies.
  const [pipeline, setPipeline] = useState<"" | "gpipe" | "1f1b">(
    saved.pipeline ?? "",
  );
  const [microbatches, setMicrobatches] = useState<number>(saved.microbatches ?? 2);
  // DCI-019: how the A tile is stored in shared memory.
  const [smemLayout, setSmemLayout] = useState<SmemLayout>(
    saved.smemLayout ?? "row",
  );
  const [speed, setSpeed] = useState<number>(saved.speed ?? 8);
  // DCI-003: lane afterglow. null = no choice made yet, so the default
  // follows prefers-reduced-motion (on, unless the reader asked for less
  // motion). Only an explicit choice is persisted.
  const [trailPref, setTrailPref] = useState<boolean | null>(
    typeof saved.trail === "boolean" ? saved.trail : null,
  );
  const reducedMotion = useReducedMotion();
  const trail = trailPref ?? !reducedMotion;
  useEffect(() => {
    localStorage.setItem(
      "twin.simSettings",
      JSON.stringify({
        n, m: mDim, k: kDim, kind, steps, tileSize, dtype, doubleBuffer,
        blockSize, speed, kvLen, prefill, execution, gpus, smemLayout,
        l2Blocks, tileOrder, groupRows, pipeline, microbatches, attention,
        specK, draftNoise, thermal, thermalSeconds, ambientC,
        operands: operandsAt, reuseCount,
        // spec_30: the selected die survives too — and "simulate this die"
        // on the anatomy page writes this key before navigating here.
        profileName: profile?.name,
        trail: trailPref ?? undefined, // dropped from the JSON until chosen
      }),
    );
  }, [n, mDim, kDim, kind, steps, tileSize, dtype, doubleBuffer, blockSize, speed, kvLen, prefill, execution, gpus, smemLayout, l2Blocks, tileOrder, groupRows, pipeline, microbatches, attention, specK, draftNoise, thermal, thermalSeconds, ambientC, profile, trailPref, operandsAt, reuseCount]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [trace, setTrace] = useState<SimState[]>([]);
  const [operands, setOperands] = useState<{ a: number[][]; b: number[][] }>({
    a: [],
    b: [],
  });
  const [effTileSize, setEffTileSize] = useState(0);
  // Resolved dims from the backend (spec_22): never re-derive the 0-sentinel.
  const [dims, setDims] = useState<{ m: number; k: number; n: number } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  const speedRef = useRef(speed);
  speedRef.current = speed;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // Load the available dies once; select the first as default.
  useEffect(() => {
    fetchProfiles()
      .then((ps) => {
        setProfiles(ps);
        // spec_30: honor a persisted profileName (falling back to the first
        // profile as before) — this is how "simulate this die" lands here.
        setProfile(
          (cur) =>
            cur ??
            ps.find((p) => p.name === saved.profileName) ??
            ps[0] ??
            null,
        );
      })
      .catch((e) => setError(String(e)));
  }, []);

  const onProfile = useCallback(
    (name: string) => {
      const next = profiles.find((p) => p.name === name);
      if (next) setProfile(next);
    },
    [profiles],
  );

  // TI-001: the host link is on only for a single-die matmul on a die with
  // link figures (thermal mode repeats the kernel on resident data).
  const hostOn =
    operandsAt === "host" && kind === "matmul" && gpus === 1 && !thermal &&
    !!profile && hostLinks.some((l) => l.profile === profile.name);

  // (Re)fetch the trace whenever the die or N changes. Backend is the engine;
  // the whole deterministic trace arrives as data and we play it back here.
  useEffect(() => {
    if (!profile) return;
    // spec_23: keep the request valid before it leaves the browser — the 422
    // is a belt-and-suspenders contract, not a user experience. A die without
    // tensor units drops back to the scalar path; an unsupported dtype snaps
    // to the die's first declared one.
    if (execution === "tensor") {
      const mult = profile.tensor?.multipliers ?? null;
      if (!mult) {
        setExecution("cuda");
        return; // state change re-runs this effect
      }
      if (!(dtype in mult)) {
        setDtype(Object.keys(mult)[0] as DType);
        return;
      }
    }
    // spec_27: same belt-and-suspenders rule — a linkless die (or a chained
    // workload) cannot scale up, so snap back to 1 GPU before the request
    // leaves the browser. The backend's 422 stays the contract.
    if (gpus === 2 && (kind !== "matmul" || !profile.link)) {
      setGpus(1);
      return; // state change re-runs this effect
    }
    // DCI-040: a pipeline needs mlp_step, a link, and microbatches that cut
    // N into slices of at least two rows; otherwise switch it off.
    const piped = pipeline !== "" && kind === "mlp_step" && !!profile.link;
    if (pipeline !== "" && !piped) {
      setPipeline("");
      return;
    }
    if (piped && (n % microbatches !== 0 || n / microbatches < 2)) {
      setMicrobatches(1);
      return;
    }
    stop();
    setCursor(0);
    simulate(profile, {
      kind,
      N: n,
      // mlp_step is square-only (nonzero M/K would 422); matmul opts in.
      M: kind === "matmul" ? mDim : 0,
      K: kind === "matmul" ? kDim : 0,
      dtype,
      seed: 0,
      tileSize,
      doubleBuffer,
      steps,
      blockSize,
      // spec_26: only the LLM workload carries the cache knobs.
      kvLen: kind === "llm_decode" ? kvLen : undefined,
      prefill: kind === "llm_decode" ? prefill : undefined,
      execution, // spec_23
      gpus: kind === "matmul" ? gpus : pipeline !== "" ? 2 : 1, // spec_27, DCI-040
      roofline: true, // DCI-016: the tile sweep for the roofline chart
      smemLayout, // DCI-019
      banks: true, // DCI-019: the bank read-out, even for "row"
      waves: true, // DCI-024: per-SM work and makespans (matmul, one die)
      l2Blocks, // DCI-029
      tileOrder,
      groupRows,
      // DCI-040: only sent when on, so other requests keep their bytes.
      ...(pipeline !== "" ? { pipeline, microbatches } : {}),
      // DCI-044: only the LLM workload carries the attention knob and books.
      ...(kind === "llm_decode" ? { attention, attentionBooks: true } : {}),
      // DCI-045: only sent when speculating, so other requests keep their bytes.
      ...(speculating ? { speculativeK: specK, draftNoise } : {}),
      // DCI-001: only sent when on, for the single-die matmul.
      ...(thermal && kind === "matmul" && gpus === 1 && profile.thermal
        ? {
            thermal: true, thermalSeconds, ...(ambientC != null ? { ambientC } : {}),
            ...(wear ? { wear: true } : {}), // DCI-133
          }
        : {}),
      // TI-001: only sent when on, for a die with host link figures. Thermal
      // mode repeats the kernel on resident data, so it wins.
      ...(hostOn ? { operands: "host" as const, reuseCount } : {}),
      // DCI-118: only sent when on, for the die whose ladder the strip showed.
      ...(pdnProfile === profile.name && gpus === 1 ? { pdn: true } : {}),
    })
      .then((res) => {
        setTrace(res.trace);
        setOperands({ a: res.a, b: res.b });
        setEffTileSize(res.tileSize);
        setDims({ m: res.m, k: res.k, n: res.n });
        setSummary(res.summary);
        setMlp(res.mlp ?? null);
        setLlm(res.llm ?? null);
      })
      .catch((e) => setError(String(e)));
  }, [profile, n, mDim, kDim, kind, steps, tileSize, dtype, doubleBuffer, blockSize, kvLen, prefill, execution, gpus, smemLayout, l2Blocks, tileOrder, groupRows, pipeline, microbatches, attention, speculating, specK, draftNoise, thermal, thermalSeconds, ambientC, wear, pdnProfile, operandsAt, reuseCount, hostLinks, stop]);

  const state = trace[cursor] ?? null;
  const done = state?.phase === "done";

  // DCI-388: the replay reads the same single-die matmul the player shows.
  // Only the fields that shape the trace are sent.
  const numericsWorkload: Workload = useMemo(
    () => ({
      kind: "matmul", N: n, M: mDim, K: kDim, dtype, seed: 0, tileSize,
      doubleBuffer, steps: 1, execution, gpus: 1, smemLayout, l2Blocks,
      tileOrder, groupRows,
      ...(hostOn ? { operands: "host" as const, reuseCount } : {}),
    }),
    [n, mDim, kDim, dtype, tileSize, doubleBuffer, execution, smemLayout, l2Blocks, tileOrder, groupRows, hostOn, reuseCount],
  );
  const numericsUnavailable =
    kind !== "matmul"
      ? "The replay reads a single matmul. Switch the workload to matmul."
      : gpus !== 1
        ? "The replay reads one die. Switch back to 1 GPU."
        : !["fp32", "fp16", "bf16"].includes(dtype)
          ? `No rounding model for ${dtype}: pick fp32, fp16 or bf16. The 8-bit and 4-bit formats need saturation and scaling rules this page does not have.`
          : null;
  // Shown in C only while it describes the trace on screen.
  const numericsShown =
    numerics && !numericsUnavailable && numerics.states === trace.length &&
    numerics.m === dims?.m && numerics.k === dims?.k && numerics.n === dims?.n &&
    numerics.tileSize === effTileSize
      ? numerics
      : null;

  // spec_27: a scale-up trace interleaves per-die states. Each die view paints
  // from the latest state carrying its own gpu index (last-known, dimmed while
  // the other die's states play); during exchange both dim and the link strip
  // pulses — the only moment it does.
  const scaleup = trace.some((s) => s.gpu != null);
  const exchanging = state?.phase === "exchange";
  const dieState = (d: number): SimState | null => {
    for (let i = Math.min(cursor, trace.length - 1); i >= 0; i--) {
      if (trace[i].gpu === d) return trace[i];
    }
    return null;
  };
  const dieDimmed = (d: number) =>
    exchanging || (state?.gpu != null && state.gpu !== d);

  // DCI-003: afterglow per die, from the trace and the cursor alone. In
  // two-die mode each die's heat counts only the states that paint it.
  const heatLanes = profile
    ? profile.sm.rows * profile.sm.cols * profile.coresPerSM.rows * profile.coresPerSM.cols
    : 0;
  const heatPerSM = profile ? profile.coresPerSM.rows * profile.coresPerSM.cols : 0;
  const heat0 = useLaneHeat(trace, cursor, {
    enabled: trail,
    lanes: heatLanes,
    lanesPerSM: heatPerSM,
    gpu: scaleup ? 0 : null,
  });
  const heat1 = useLaneHeat(trace, cursor, {
    enabled: trail && scaleup,
    lanes: heatLanes,
    lanesPerSM: heatPerSM,
    gpu: 1,
  });

  // spec_06/spec_26: the op list driving the panels and pipeline — mlp and
  // llm ops share the MlpOp wire shape, so everything downstream is common.
  const opsList = mlp?.ops ?? llm?.ops ?? null;

  // The matmul op the panels (and tiling counters) describe — the current
  // op, or the nearest preceding matmul during pointwise ops / done.
  const displayOpIdx = (() => {
    if (!opsList) return null;
    let i = state?.opIndex ?? (done ? opsList.length - 1 : 0);
    while (i > 0 && opsList[i].kind === "pointwise") i--; // DCI-044: fused shows too
    return i;
  })();

  // What the matrix panels show. For plain matmul it's A×B=C over the whole
  // trace; for a training/decode run it's the display op's operands over
  // that op's slice of the trace.
  const panel = (() => {
    // spec_27: die 1's tile coordinates are die-local (each die re-tiles its
    // own row-slice), so the single-C replay would paint its writebacks into
    // the wrong rows. Honest over clever: skip the panels in 2-GPU mode.
    if (scaleup) return null;
    if (!opsList) {
      return {
        a: operands.a, b: operands.b, trace, cursor,
        aLabel: "A", bLabel: "B", cLabel: "C",
        fused: null,
      };
    }
    const opIdx = displayOpIdx ?? 0;
    const op = opsList[opIdx];
    if (!op || op.kind === "pointwise" || !op.a || !op.b) return null;
    const start = trace.findIndex((s) => s.opIndex === opIdx);
    let end = start;
    while (end + 1 < trace.length && trace[end + 1].opIndex === opIdx) end++;
    const upto = Math.min(done ? end : cursor, end);
    const slice = start >= 0 && upto >= start ? trace.slice(start, upto + 1) : [];
    return {
      a: op.a, b: op.b, trace: slice, cursor: slice.length - 1,
      aLabel: op.aLabel ?? "A", bLabel: op.bLabel ?? "B", cLabel: op.cLabel ?? "C",
      fused: op.kind === "fused" ? { opIdx, start } : null,
    };
  })();

  // Losses known at the cursor: step i's loss exists once its δ2 op has run
  // (position 3 in the 8-op pipeline).
  const lossesSoFar = mlp
    ? done
      ? mlp.loss
      : state?.opIndex != null
        ? mlp.loss.slice(
            0,
            Math.floor(state.opIndex / mlp.opsPerStep) +
              (state.opIndex % mlp.opsPerStep >= 3 ? 1 : 0),
          )
        : []
    : null;

  // spec_26: OpPipeline is reused as-is via a per-token MlpInfo view — ops
  // per token vary (6+2B matmuls), so the strip shows the current token.
  const llmPipeline = llm
    ? (() => {
        const starts: number[] = [];
        let acc = 0;
        for (const c of llm.opsPerToken) {
          starts.push(acc);
          acc += c;
        }
        const tok = Math.min(
          state?.stepIndex ?? (done ? llm.opsPerToken.length - 1 : 0),
          llm.opsPerToken.length - 1,
        );
        const s0 = starts[tok] ?? 0;
        const count = llm.opsPerToken[tok] ?? 0;
        const info: MlpInfo = {
          ops: llm.ops.slice(s0, s0 + count),
          opsPerStep: Math.max(count, 1),
          loss: [],
          eta: 0,
        };
        return {
          info,
          currentOp: state?.opIndex != null ? state.opIndex - s0 : null,
          token: tok,
        };
      })()
    : null;

  // spec_26: the live decode read-outs — KV length grows per token while the
  // per-token intensity falls; the regime flips when it crosses the ridge.
  const llmLive =
    llm && summary
      ? (() => {
          const tok = Math.min(
            state?.stepIndex ?? (done ? llm.kvLen.length - 1 : 0),
            llm.kvLen.length - 1,
          );
          const intensity = llm.intensity[tok];
          return {
            kvLen: llm.kvLen[tok],
            token: tok + 1,
            tokens: llm.kvLen.length,
            intensity,
            intensities: llm.intensity,
            regime:
              intensity < summary.ridgePoint
                ? ("memory" as const)
                : ("compute" as const),
            prefill: llm.prefill,
          };
        })()
      : null;

  // Tiling counters (derived from the trace up to the cursor). For a training
  // run they describe the display op only — totals are per matmul, not per run.
  const rm = dims?.m ?? n; // resolved dims; fall back to n pre-fetch
  const rk = dims?.k ?? n;
  const rn = dims?.n ?? n;
  // DCI-044: the fused op has query and key blocks, not C-tiles; its
  // counters live in the fused panel and the attention books instead.
  const tilingActive =
    effTileSize > 0 && effTileSize < Math.max(rm, rk, rn) &&
    !(displayOpIdx !== null && opsList?.[displayOpIdx]?.kind === "fused");
  const tilingScope = trace
    .slice(0, cursor + 1)
    .filter((s) => displayOpIdx === null || s.opIndex === displayOpIdx);
  const tiling = tilingActive
    ? {
        hbmLoads: tilingScope.filter((s) => s.phase === "load").length,
        tilesDone: tilingScope.filter((s) => s.phase === "writeback").length,
        // The C-tile grid is M×N (spec_22). In 2-GPU mode each die re-tiles
        // its own row-slice, so the honest total is the trace's own count.
        tilesTotal: scaleup
          ? trace.filter((s) => s.phase === "writeback").length
          : Math.ceil(rm / effTileSize) * Math.ceil(rn / effTileSize),
      }
    : null;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    // restart if finished
    setCursor((c) => (trace[c]?.phase === "done" ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on costly states (slow HBM loads) so stalls are visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= trace.length - 1) {
          stop();
          return trace.length - 1;
        }
        dwell.current = Math.min(trace[next]?.cycleCost ?? 1, MAX_DWELL);
        return next;
      });
    };
    const ms = Math.max(40, 600 / speedRef.current);
    timer.current = window.setInterval(tick, ms);
  }, [trace, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, trace.length - 1));
  }, [trace, stop]);

  const reset = useCallback(() => {
    stop();
    setCursor(0);
  }, [stop]);

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  // Sim keyboard shortcuts (spec_21 #1): space run/pause, → step, R reset.
  useEffect(() => {
    if (page !== "sim") return;
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement)
        return;
      if (e.code === "Space") {
        e.preventDefault();
        running ? stop() : run();
      } else if (e.code === "ArrowRight") {
        step();
      } else if (e.code === "KeyR") {
        reset();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [page, running, run, stop, step, reset]);

  return (
    <div className="app dell">
      <header>
        <h1>GPU&nbsp;Die</h1>
        <nav className="nav">
          <button
            className={page === "sim" ? "active" : ""}
            onClick={() => setPage("sim")}
          >
            Simulator
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Die anatomy
          </button>
          <button
            className={page === "live" ? "active" : ""}
            onClick={() => setPage("live")}
          >
            Live CUDA
          </button>
        </nav>
        {page === "sim" && (
          <>
            {summary && (
              summary.host?.regime === "link" ? (
                <span className="badge badge-memory">Link-bound</span>
              ) : (
                <span className={`badge badge-${summary.regime}`}>
                  {summary.regime === "memory" ? "Memory-bound" : "Compute-bound"}
                </span>
              )
            )}
            <span className="sub">
              {state?.phase === "upload" || state?.phase === "download"
                ? "waiting on the host link · "
                : state?.stalled ? "waiting on HBM · " : ""}cycle {state?.cycle ?? 0}
            </span>
          </>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && (
        <ErrorBoundary label="anatomy">
          <AnatomyPage
            // spec_30: "simulate this die" — set the mapped profile (the
            // persistence effect writes twin.simSettings) and switch tabs.
            // The reader's N / tile size / dtype survive; only the die moves.
            onSimulate={(name) => {
              const next = profiles.find((p) => p.name === name);
              if (next) {
                setProfile(next);
                setPage("sim");
              }
            }}
          />
        </ErrorBoundary>
      )}

      {page === "live" &&
        (() => {
          // The live view targets the machine's real die (spec_07); fall back
          // to the first profile so the page still renders before load.
          const liveProfile =
            profiles.find((p) => p.name === "RTX-4060-Laptop") ?? profiles[0];
          return liveProfile ? (
            <ErrorBoundary label="Live CUDA">
              <LivePage profile={liveProfile} />
            </ErrorBoundary>
          ) : null;
        })()}

      {page === "sim" && (
        <>
      <div className="an-hero">
        <h2>Matrix multiply simulator</h2>
        <p>
          Pick a die and a workload, then play the trace to watch each load,
          compute, and writeback phase move through the silicon.
        </p>
      </div>
      <div className="stage">
        <div className="an-card" id="sim-stage">
        {error && <div className="mini an-error">{error}</div>}
        {profile && !scaleup && (
          <DieView
            profile={profile}
            state={state}
            heat={heat0}
            hostLink={summary?.host?.label ?? null}
          />
        )}
        {profile && scaleup && (
          <>
            <div className="scaleup-row">
              <DieView
                profile={profile}
                state={dieState(0)}
                label="GPU 0"
                dimmed={dieDimmed(0)}
                heat={heat0}
              />
              <div className={`link-strip${exchanging ? " exchanging" : ""}`}>
                <span>{profile.link?.label ?? "LINK"}</span>
              </div>
              <DieView
                profile={profile}
                state={dieState(1)}
                label="GPU 1"
                dimmed={dieDimmed(1)}
                heat={heat1}
              />
            </div>
            <div className="mini">
              one logical trace, two die views — real dies run concurrently;
              the scale-up speedup in Counters uses the max()-based cost
            </div>
          </>
        )}
        {profile && (
          <button
            className="mini"
            onClick={() =>
              downloadSvgFrom(
                document.getElementById("sim-stage"),
                `${profile.name}-die`,
              )
            }
          >
            Download die SVG
          </button>
        )}
        {summary?.smem && !scaleup && (
          <BankStrip smem={summary.smem} loading={state?.phase === "load"} />
        )}
        {mlp && (
          <OpPipeline mlp={mlp} currentOp={state?.opIndex ?? null} done={done} />
        )}
        {llmPipeline && (
          <>
            <div className="mini">
              {llm?.prefill
                ? `prompt block ${llmPipeline.token + 1}`
                : llm?.specPasses
                  ? `speculative pass ${llmPipeline.token + 1}`
                  : `token ${llmPipeline.token + 1}`}{" "}
              of {llm?.opsPerToken.length}
            </div>
            <OpPipeline
              mlp={llmPipeline.info}
              currentOp={llmPipeline.currentOp}
              done={done}
            />
          </>
        )}
        {scaleup && (
          <div className="mini">
            matrix panels are single-GPU views — die 1 writes die-local rows,
            so switch back to 1 GPU to watch C fill cell by cell
          </div>
        )}
        {panel?.fused && llm?.fusedBlocks && (
          <FusedPanel
            q={panel.a}
            k={panel.b}
            blocks={llm.fusedBlocks.filter((b) => b.opIndex === panel.fused?.opIdx)}
            cursor={panel.fused.start + panel.cursor}
            state={panel.trace[panel.cursor] ?? null}
          />
        )}
        {panel && !panel.fused && trace.some((s) => s.mma) && (
          <SystolicPanel
            trace={trace}
            cursor={cursor}
            a={panel.a}
            b={panel.b}
            tileSize={effTileSize}
            tensor={profile?.tensor}
            opIndex={opsList ? displayOpIdx : null}
            running={running}
            stepMs={
              Math.max(40, 600 / speed) *
              Math.max(1, Math.min(state?.cycleCost ?? 1, MAX_DWELL))
            }
          />
        )}
        {panel && !panel.fused && (
          <MatrixPanels
            a={panel.a}
            b={panel.b}
            trace={panel.trace}
            cursor={panel.cursor}
            tileSize={effTileSize}
            aLabel={panel.aLabel}
            bLabel={panel.bLabel}
            cLabel={panel.cLabel}
            numerics={numericsShown}
          />
        )}
        </div>
      </div>

      <aside className="controls">
        <Controls
          profiles={profiles}
          profileName={profile?.name ?? ""}
          onProfile={onProfile}
          kind={kind}
          steps={steps}
          onKind={setKind}
          onSteps={setSteps}
          n={n}
          m={mDim}
          kDim={kDim}
          kvLen={kvLen}
          prefill={prefill}
          onKvLen={setKvLen}
          onPrefill={setPrefill}
          attention={attention}
          onAttention={setAttention}
          thermal={thermal}
          onThermal={setThermal}
          thermalSeconds={thermalSeconds}
          onThermalSeconds={setThermalSeconds}
          ambientC={ambientC}
          onAmbientC={setAmbientC}
          specK={specK}
          onSpecK={setSpecK}
          draftNoise={draftNoise}
          onDraftNoise={setDraftNoise}
          tileSize={tileSize}
          dtype={dtype}
          execution={execution}
          onExecution={setExecution}
          gpus={gpus}
          onGpus={setGpus}
          doubleBuffer={doubleBuffer}
          blockSize={blockSize}
          speed={speed}
          running={running}
          done={done}
          phaseLabel={phaseLabel(
            state,
            opsList ? n : rk,
            opsList,
            mlp
              ? "training run complete"
              : llm
                ? llm.prefill
                  ? "prefill run complete"
                  : "decode run complete"
                : scaleup
                  ? "C assembled on both dies · done"
                  : "results written to C · done",
            profile?.link?.label ?? null,
          )}
          onN={setN}
          onM={setMDim}
          onKDim={setKDim}
          onTileSize={setTileSize}
          onDtype={setDtype}
          onDoubleBuffer={setDoubleBuffer}
          onBlockSize={setBlockSize}
          smemLayout={smemLayout}
          onSmemLayout={setSmemLayout}
          l2Blocks={l2Blocks}
          onL2Blocks={setL2Blocks}
          tileOrder={tileOrder}
          onTileOrder={setTileOrder}
          groupRows={groupRows}
          onGroupRows={setGroupRows}
          pipeline={pipeline}
          onPipeline={setPipeline}
          microbatches={microbatches}
          onMicrobatches={setMicrobatches}
          hasLink={!!profile?.link}
          operandsAt={operandsAt}
          onOperandsAt={setOperandsAt}
          reuseCount={reuseCount}
          onReuseCount={setReuseCount}
          hostLink={hostLinks.find((l) => l.profile === profile?.name) ?? null}
          onSpeed={setSpeed}
          onRun={run}
          onStep={step}
          onReset={reset}
        />
        <TunerPanel
          profile={profile}
          workload={{
            kind, N: n, M: mDim, K: kDim, dtype, seed: 0, tileSize,
            doubleBuffer, steps, blockSize, execution, gpus: 1, smemLayout,
            l2Blocks, tileOrder, groupRows,
          }}
          current={{ effectiveTile: effTileSize, doubleBuffer, execution }}
          onApply={(c) => {
            // DCI-005: load a searched configuration into the player.
            setGpus(1);
            setExecution(c.execution);
            setDoubleBuffer(c.doubleBuffer);
            setTileSize(c.tileSize);
          }}
        />
        <Counters
          state={state}
          tiling={tiling}
          summary={summary}
          losses={lossesSoFar}
          profile={profile}
          llm={llmLive}
          tileSize={effTileSize}
          execution={execution}
          dtype={dtype}
          trace={trace}
          cursor={cursor}
        />
        {summary?.attention && kind === "llm_decode" && (
          <AttentionBooks books={summary.attention} profileName={profile?.name ?? ""} />
        )}
        {profile && gpus === 1 && (
          <DroopStrip
            profileName={profile.name}
            traceOn={pdnProfile === profile.name}
            tracePdn={pdnProfile === profile.name ? summary?.pdn : null}
            onTracePdn={(on) => setPdnProfile(on ? profile.name : null)}
          />
        )}
        {profile && (
          <NumericsPanel
            profile={profile}
            workload={numericsWorkload}
            unavailable={numericsUnavailable}
            a={operands.a}
            b={operands.b}
            traceLength={trace.length}
            cursor={cursor}
            initiallyOn={numericsLink}
            onResult={setNumerics}
          />
        )}
        {profile && (
          <MoePanel
            profile={profile}
            dtype={dtype}
            execution={execution}
            doubleBuffer={doubleBuffer}
            initiallyOpen={moeLink}
          />
        )}
        {summary?.thermal && kind === "matmul" && (
          <ThermalStrip t={summary.thermal} wear={wear} onWear={setWear} />
        )}
        {summary?.speculative && llm?.specPasses && (
          <SpecPanel
            spec={summary.speculative}
            passes={llm.specPasses}
            pass={Math.min(state?.stepIndex ?? (done ? llm.specPasses.length - 1 : 0), llm.specPasses.length - 1)}
          />
        )}
        {summary?.waves && <SmStrip waves={summary.waves} />}
        {summary?.pipeline && (
          <div className="an-panel">
            <h2>Pipeline</h2>
            <PipelineStrip p={summary.pipeline} cursor={cursor} />
            <div className="stat pipe-speedup" data-speedup={summary.pipeline.speedup}>
              <span>speedup against one die</span>
              <span>×{summary.pipeline.speedup.toFixed(2)}</span>
            </div>
            <div className="stat">
              <span>dies idle (bubble)</span>
              <span>{Math.round(summary.pipeline.bubbleFraction * 100)}%</span>
            </div>
            <div className="stat">
              <span>cycles, two dies · one die</span>
              <span>
                {summary.pipeline.makespanCycles} · {summary.pipeline.oneDieCycles}
              </span>
            </div>
            <div className="stat">
              <span>activations held on die 0</span>
              <span>{summary.pipeline.stashBytes} B</span>
            </div>
            <div className="stat">
              <span>link transfer, each way</span>
              <span>{summary.pipeline.transferCycles} cycles</span>
            </div>
          </div>
        )}
        <Legend trail={trail} onTrail={setTrailPref} />
      </aside>
        </>
      )}
    </div>
  );
}
