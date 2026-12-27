import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchNamespace, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ClusterView } from "./components/ClusterView";
import { NamespaceControls } from "./components/NamespaceControls";
import { NamespaceCounters } from "./components/NamespaceCounters";
import { CeilingSweep } from "./components/CeilingSweep";
import { PolicyBetPanel } from "./components/PolicyBetPanel";
import { DisksPage } from "./components/DisksPage";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  ClusterAnatomy,
  Constant,
  FileState,
  PolicyRule,
  Pool,
  ScenarioInfo,
  SweepRow,
} from "./types";
import { AccessTimeToggle } from "./components/AccessTimeToggle";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "namespace" | "disks" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#disks")) return "disks";
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "namespace";
}

// #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&step=N
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.slice(1).split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

// null means the default trace.
function scenarioFromHash(): string | null {
  return hashParams().scenario ?? null;
}

// Deep-link into the trace: #step=N (clamped) or #phase=<name> (first
// matching state). Returns null when the hash names neither.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParams();
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

const PAGE_HASH: Record<Page, string> = {
  namespace: "",
  disks: "disks",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace plays on the trace page (#scenario=<id>); null is the default.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages append their own
    // deep-link segments (#anatomy/<region>, #tour/<step>, #step=N). The
    // namespace page's hash is empty, so check it explicitly.
    // Coming back to the trace page keeps the chosen scenario in the URL.
    const want =
      page === "namespace" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(disks|anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ClusterAnatomy | null>(null);
  const [trace, setTrace] = useState<FileState[]>([]);
  const [cursor, setCursor] = useState(0);
  const [viz, setViz] = useState<Viz | null>(null);
  const [pools, setPools] = useState<Pool[]>([]);
  const [policy, setPolicy] = useState<PolicyRule[]>([]);
  const [constants, setConstants] = useState<Constant[]>([]);
  const [sweep, setSweep] = useState<SweepRow[]>([]);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();
  // The tour's cursor indexes the default trace, so it never sees a scenario.
  const liveScenario = page === "tour" ? null : scenario;

  const traceRef = useRef<FileState[]>([]);
  traceRef.current = trace;
  const timer = useRef<number | null>(null);
  // Apply a #step=/#phase= deep link only on the first successful load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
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

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchNamespace(liveScenario)])
      .then(([an, ns]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(ns.trace);
        setViz(ns.viz ?? null);
        setPools(ns.pools ?? []);
        setPolicy(ns.policy ?? []);
        setConstants(ns.constants ?? []);
        setSweep(ns.ceilingSweep ?? []);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(ns.trace);
          if (start !== null) setCursor(start);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled server-side).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = trace[cursor] ?? null;
  const whatIf = scenarios.find((s) => s.id === scenario) ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the idle months on the hybrid pool) so the
      // passing of time is visible.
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

  // The two traces share their seven phases, so the cursor stays put: the
  // same step is compared with tracking on and off.
  const pickScenario = (id: string | null) => {
    stop();
    setScenario(id);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
    );
  };

  // Follow the hash after load: in-page links (the use-case page's "Go
  // deeper" buttons), the back button, and a #step=/#phase= link typed into
  // an open tab all change the hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      if (pageFromHash() === "namespace") setScenario(scenarioFromHash());
      const start = initialStepFromHash(traceRef.current);
      if (start !== null) {
        stop();
        setCursor(start);
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [stop]);

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const fileName = state ? state.filePath.split("/").pop() : undefined;
  const poolName = (id: string) => pools.find((p) => p.id === id)?.name ?? id;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerScale H710 and A310</h1>
        <nav className="nav">
          <button
            className={page === "namespace" ? "active" : ""}
            onClick={() => setPage("namespace")}
          >
            One file, three pools
          </button>
          <button
            className={page === "disks" ? "active" : ""}
            onClick={() => setPage("disks")}
          >
            The sixty disks
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the cluster
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Components &amp; options
          </button>
          <button
            className={page === "usecases" ? "active" : ""}
            onClick={() => setPage("usecases")}
          >
            Use cases
          </button>
          <button
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {page === "namespace" && (
          <span className="sub">
            {state ? `${state.label} · day ${state.elapsedDays}` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "disks" && <DisksPage level={level} />}
      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}

      {page === "tour" && (
        <div className="tour-page">
          {(tourError || error) && (
            <div className="mini an-error">{tourError ?? error}</div>
          )}
          {tour && anatomy && (
            <TourPlayer
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              // ClusterView draws the map plus a margin and two caption
              // lines: (100 + 5) x (60 + 5 + 6.5).
              stageAspect={(tour.mapWidth + 5) / (tour.mapHeight + 11.5)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the namespace page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ClusterView
                  anatomy={anatomy}
                  active={stage.lit}
                  filePool={state?.filePool ?? null}
                  fileName={fileName}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      File trace: <strong>{state.label}</strong> · day{" "}
                      {state.elapsedDays} · on the {poolName(state.filePool)} ·
                      policy moves {state.movesDone} · path changes{" "}
                      {state.pathChanges} · read ceiling{" "}
                      {state.readMbps.toLocaleString("en-US")} MB/s
                      (illustrative)
                    </p>
                  )}
                  {selectedRegion && (
                    <div>
                      <h2>{selectedRegion.label}</h2>
                      <p className="tour-trace">{selectedRegion.description}</p>
                    </div>
                  )}
                </>
              }
            />
          )}
        </div>
      )}

      {page === "namespace" && (
        <>
          <div className="an-hero">
            <h2>{whatIf ? whatIf.title : "A tier is the computer in front of the disks"}</h2>
            {whatIf ? (
              <p>{whatIf.summary}</p>
            ) : level <= 2 ? (
              <p>
                Dell sells two PowerScale storage nodes built on spinning
                hard disks: the H710, which it calls hybrid, and the A310,
                which it calls archive. A node is one storage computer, and
                several of them run Dell's OneFS software as one cluster with
                one shared file system. Dell's own pages give the two
                products the same box: four nodes and sixty hard disks,
                holding the same amount. What differs is the processor in
                each node, sixteen cores in the H710 and eight in the A310.
                This page follows one file through a cluster with three
                groups of nodes, called node pools. A rule moves the file
                from pool to pool as it gets older. Watch two things. The
                file's address, called its path, never changes. Its reading
                speed drops at each move, and on the A310 pool it drops
                because of the processor, not the disks. Every speed shown
                is illustrative, because Dell publishes none.
              </p>
            ) : (
              <p>
                Dell's two current hard-disk PowerScale platforms, the H710
                (hybrid) and the A310 (archive), share a chassis on Dell's
                own pages: four nodes, sixty 3.5-inch drives, 120 TB to
                1.4 PB. The node differs: sixteen cores and 192 GB against
                eight cores and 96 GB. So a buyer choosing between them is
                choosing processor and memory per spindle, not terabytes.
                This trace follows one file across a OneFS cluster of three
                node pools as a SmartPools file pool policy moves it from
                flash to the H710 pool to the A310 pool. Its path never
                changes, and its read ceiling falls at each move for a
                reason the map names. Every rate is an illustrative
                constant: neither Dell page gives a throughput figure.
              </p>
            )}
            <button
              className="primary namespace-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ClusterView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  filePool={state?.filePool ?? null}
                  fileName={fileName}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              <div className="mini an-hint">
                {level <= 2 ? (
                  <>
                    Lit blocks are the parts working at this step. The white
                    tag hanging from the top band is the file, and it slides
                    to another pool when the nightly job moves it. Compare
                    the H710 and A310 columns: same disks, half the processor
                    blocks. In each pool's read ceilings box the lit bar is
                    the lowest limit, the one that sets the speed. The step
                    worth pausing on is the move to the A310 pool, where the
                    lit bar changes from disk to cpu. Click a block to see
                    what it is.
                  </>
                ) : (
                  <>
                    Highlighted blocks are the parts doing work at this
                    step; the white tag under the namespace is the file. The
                    step that repays a pause is <em>policy-a</em>: the file
                    reaches the A310 pool, the disk bar is the same length
                    as the H710 pool's, and the binding bar is now cpu. Bars
                    share one linear scale set by the hard-disk pools; a
                    ceiling beyond it is drawn full and marked. Click a
                    block to pin what it is.
                  </>
                )}
              </div>
              <CeilingSweep
                sweep={sweep}
                pools={pools}
                constant={constants.find((c) => c.id === "mbps_per_core") ?? null}
              />
              <PolicyBetPanel level={level} />
            </div>
          </div>

          <aside className="controls">
            <AccessTimeToggle
              scenarios={scenarios}
              current={scenario}
              onPick={pickScenario}
            />
            <NamespaceControls
              trackingOff={scenario !== null}
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <NamespaceCounters
              state={state}
              trace={trace}
              viz={viz}
              pools={pools}
              stepIndex={cursor}
              stepCount={trace.length}
              level={level}
            />
            {selectedRegion && (
              <section className="an-panel">
                <h2>{selectedRegion.label}</h2>
                <p className="an-desc">{selectedRegion.description}</p>
              </section>
            )}
            {policy.length > 0 && (
              <section className="an-panel policy-list">
                <h2>This cluster's file pool policy</h2>
                <div className="mini">
                  Tried top to bottom when the SmartPools job runs; the first
                  rule that fits wins. These rules are this twin's own.
                </div>
                <ul>
                  {policy.map((r) => (
                    <li key={r.order}>
                      {r.matches}: {poolName(r.target)}
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {anatomy && (
              <section className="an-panel">
                <Legend
                  regions={anatomy?.regions ?? []}
                  kindLabel={(k) => (KIND_LABEL as Record<string, string>)[k] ?? k}
                />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
