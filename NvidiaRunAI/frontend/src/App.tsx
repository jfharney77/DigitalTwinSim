import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  BORROW_MEAN_CHOICES,
  DEFAULT_BORROW_MEAN,
  DEFAULT_SCENARIO,
  SCENARIO_IDS,
  fetchAnatomy,
  fetchCheckpointing,
  fetchSchedule,
  fetchScenarios,
  fetchTopology,
  fetchPower,
  BUDGET_CHOICES,
  POWER_POLICIES,
  fetchTour,
  TOPOLOGY_DAYS,
  runSchedule,
} from "./api";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { AnatomyPage, KIND_LABEL, KIND_SWATCH } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PoolView, PROJECT_COLOUR } from "./components/PoolView";
import { LedgerTable } from "./components/LedgerTable";
import { CheckpointPanel } from "./components/CheckpointPanel";
import { TopologyPanel } from "./components/TopologyPanel";
import { PowerPanel } from "./components/PowerPanel";
import { ThrashStrip, thrashFromHash } from "./components/ThrashStrip";
import type { TopologyChoice } from "./components/TopologyPanel";
import { ScheduleControls } from "./components/ScheduleControls";
import { ScheduleCounters } from "./components/ScheduleCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  CheckpointModel,
  CheckpointResponse,
  Explain,
  RunResponse,
  RunSummary,
  Scenario,
  ScenarioInfo,
  PoolAnatomy,
  PoolInfo,
  RegionKind,
  ScheduleState,
  PowerResponse,
  TopologyModel,
  TopologyResponse,
  TopologyState,
} from "./types";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "schedule" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "schedule";
}

const PAGE_HASH: Record<Page, string> = {
  schedule: "",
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

// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
//   #checkpoint=young · #checkpoint=young&mb=<minutes> · either with &step=N
//   #topology=node|flat · &day=the-split-gang · &consolidate=off (DCI-103)
// All of them fall through pageFromHash() and land on the default page.
export function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario|checkpoint|mb|topology|day|consolidate|power|pp|thrash|tp|to|tk|tr|tm|tg)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// The checkpoint switch (DCI-104): #checkpoint=young plays the day with
// intervals set from the interruption rate, and &mb= names the slider's
// position, the mean minutes a borrower runs before a reclaim.
function checkpointFromHash(): { on: boolean; borrowMean: number } {
  const p = hashParams();
  const mb = Number(p.mb);
  return {
    on: p.checkpoint === "young",
    borrowMean: BORROW_MEAN_CHOICES.includes(mb) ? mb : DEFAULT_BORROW_MEAN,
  };
}

function checkpointHash(borrowMean: number): string {
  return borrowMean === DEFAULT_BORROW_MEAN
    ? "checkpoint=young"
    : `checkpoint=young&mb=${borrowMean}`;
}

// Placement by server (DCI-103): #topology=node plays the day placed by best
// fit over servers, #topology=flat the day as served with its servers shown.
function topologyFromHash(): TopologyChoice {
  const p = hashParams();
  return {
    on: p.topology === "node" || p.topology === "flat",
    placement: p.topology === "flat" ? "flat" : "node",
    day: p.day && TOPOLOGY_DAYS.includes(p.day) ? p.day : "day",
    consolidate: p.consolidate !== "off",
  };
}

function topologyHash(t: TopologyChoice): string {
  let h = `topology=${t.placement}`;
  if (t.day !== "day") h += `&day=${t.day}`;
  if (t.placement === "node" && !t.consolidate) h += "&consolidate=off";
  return h;
}

// A power budget (DCI-128): #power=<percent>&pp=<policy> opens the panel. It
// does not replace the trace, so it combines with every other switch.
function powerFromHash(): { on: boolean; budgetPct: number; policy: string } {
  const p = hashParams();
  const pct = Number(p.power);
  return {
    on: BUDGET_CHOICES.includes(pct),
    budgetPct: BUDGET_CHOICES.includes(pct) ? pct : 70,
    policy: p.pp && POWER_POLICIES.includes(p.pp) ? p.pp : "marginal",
  };
}

// The starting cursor a #step=/#phase= link names, or null when it names none.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace plays: the happy path, or the failure scenario (#scenario=).
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const pageRef = useRef(page);
  pageRef.current = page;
  // The checkpoint switch and its slider, for the happy path only.
  const [checkpoint, setCheckpoint] = useState(checkpointFromHash);
  const checkpointRef = useRef(checkpoint);
  checkpointRef.current = checkpoint;
  const [checkpointModel, setCheckpointModel] = useState<CheckpointModel | null>(null);
  // Placement by server, for the happy path only; exclusive with the
  // checkpoint switch (each replaces the trace).
  const [topology, setTopology] = useState<TopologyChoice>(topologyFromHash);
  const topologyRef = useRef(topology);
  topologyRef.current = topology;
  const [topologyModel, setTopologyModel] = useState<TopologyModel | null>(null);
  const [power, setPower] = useState(powerFromHash);
  const [powerData, setPowerData] = useState<PowerResponse | null>(null);
  useEffect(() => {
    if (!power.on) return;
    let stale = false;
    fetchPower(power.budgetPct, power.policy)
      .then((d) => {
        if (!stale) setPowerData(d);
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [power.on, power.budgetPct, power.policy]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in the
    // address, so the link still names what is on screen.
    const want =
      page === "schedule" && scenarioRef.current !== DEFAULT_SCENARIO
        ? `scenario=${scenarioRef.current}`
        : page === "schedule" && topologyRef.current.on
        ? topologyHash(topologyRef.current)
        : page === "schedule" && checkpointRef.current.on
        ? checkpointHash(checkpointRef.current.borrowMean)
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = PAGE_HASH[page]
      ? h.startsWith(`#${PAGE_HASH[page]}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<PoolAnatomy | null>(null);
  const [trace, setTrace] = useState<ScheduleState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [pool, setPool] = useState<PoolInfo | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace
  // and starts from its own first step (or the step its link names).
  const appliedFor = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<ScheduleState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The tour narrates the happy path, so it always plays that trace.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;

  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  // While a lab is open the trace below is the reader's own scenario, run by
  // the backend's scheduler (POST /api/schedule), not the fixed one.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labScenario, setLabScenario] = useState<Scenario | null>(null);
  const [runSummary, setRunSummary] = useState<RunSummary | null>(null);
  // Every workload of the day by name, for the lab's checkboxes: the
  // longest job list any response has carried.
  const [allJobs, setAllJobs] = useState<{ id: string; name: string }[]>([]);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const labRun = labsOpen && page !== "tour" ? labScenario : null;
  const labKey = labRun ? JSON.stringify(labRun) : "";
  const playedLabKey = useRef("");

  useEffect(() => {
    fetchLabs()
      .then(setLabs)
      .catch(() => setLabs([])); // no labs; the trace still plays
    fetchExplain()
      .then(setExplains)
      .catch(() => setExplains([]));
  }, [level]);

  // Labs: a lab's start scenario becomes the scenario the inputs edit.
  const loadLabStart = useCallback((lab: Lab) => {
    setLabScenario(lab.start);
  }, []);
  const selectLab = useCallback((lab: Lab) => {
    window.location.hash = `lab=${lab.id}`;
  }, []);
  // Apply a #lab=<id> deep link once the labs arrive.
  const labHashApplied = useRef(false);
  useEffect(() => {
    if (labHashApplied.current || labs.length === 0) return;
    labHashApplied.current = true;
    const lab = labs.find((l) => l.id === labFromHash().id);
    if (lab) loadLabStart(lab);
  }, [labs, loadLabStart]);
  const labsRef = useRef<Lab[]>([]);
  labsRef.current = labs;

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the happy path still plays
  }, [level]);

  // The picker: a new scenario is a new trace, so playback stops and the
  // address names it.
  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      window.history.replaceState(
        null,
        "",
        id !== DEFAULT_SCENARIO
          ? `#scenario=${id}`
          : topologyRef.current.on
          ? `#${topologyHash(topologyRef.current)}`
          : checkpointRef.current.on
          ? `#${checkpointHash(checkpointRef.current.borrowMean)}`
          : window.location.pathname + window.location.search,
      );
      setScenario(id);
    },
    [stop],
  );

  // The checkpoint trace is the happy path's day, so it plays only there,
  // and never under the tour (which narrates the default day) or a lab.
  const liveTopology =
    topology.on && page !== "tour" && scenario === DEFAULT_SCENARIO && !labRun
      ? topologyHash(topology)
      : null;
  const liveCheckpoint =
    checkpoint.on && !liveTopology && page !== "tour" && scenario === DEFAULT_SCENARIO && !labRun
      ? checkpoint.borrowMean
      : null;
  const chooseCheckpoint = useCallback((on: boolean, borrowMean: number) => {
    window.history.replaceState(
      null,
      "",
      on ? `#${checkpointHash(borrowMean)}` : window.location.pathname + window.location.search,
    );
    setCheckpoint({ on, borrowMean });
    if (on) setTopology((t) => ({ ...t, on: false }));
  }, []);
  const chooseTopology = useCallback((next: TopologyChoice) => {
    window.history.replaceState(
      null,
      "",
      next.on ? `#${topologyHash(next)}` : window.location.pathname + window.location.search,
    );
    setTopology(next);
    if (next.on) setCheckpoint((c) => ({ ...c, on: false }));
  }, []);

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let stale = false;
    Promise.all([
      fetchAnatomy(),
      labRun
        ? runSchedule(labRun)
        : liveTopology !== null
        ? fetchTopology(topology.day, topology.placement, topology.consolidate)
        : liveCheckpoint !== null
        ? fetchCheckpointing(liveCheckpoint)
        : fetchSchedule(liveScenario),
    ])
      .then(([an, po]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setPool(po.pool);
        setIntro({ title: po.introTitle, body: po.intro });
        setRunSummary("summary" in po ? (po as RunResponse).summary : null);
        // The same nine steps either way, so the cursor stays where it is
        // when the switch or the slider moves.
        setCheckpointModel(
          "checkpointing" in po ? (po as CheckpointResponse).checkpointing : null,
        );
        setTopologyModel("topology" in po ? (po as TopologyResponse).topology : null);
        setAllJobs((known) => (po.pool.jobs.length > known.length ? po.pool.jobs : known));
        if (labKey) {
          // A new lab scenario is a new trace: show its closing ledger. A
          // reading-level refetch of the same scenario leaves the cursor.
          if (playedLabKey.current !== labKey) {
            stop();
            setCursor(po.trace.length - 1);
          }
          playedLabKey.current = labKey;
          return;
        }
        if (playedLabKey.current) {
          // Back from a lab to a fixed trace: start it from the top.
          playedLabKey.current = "";
          if (pageRef.current !== "tour") {
            stop();
            setCursor(initialStepFromHash(po.trace) ?? 0);
          }
          appliedFor.current = liveScenario;
          return;
        }
        if (appliedFor.current !== liveScenario) {
          const first = appliedFor.current === null;
          appliedFor.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (pageRef.current === "tour") {
            // The tour owns the cursor while its page is open.
          } else if (s !== null) setCursor(s);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario, labKey, liveCheckpoint, liveTopology]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the step that costs something (the eviction) so the
      // cost is visible.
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

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      const nextPage = pageFromHash();
      setPage(nextPage);
      // #labs and #lab=<id> open the labs on the trace page; any other
      // hash closes them and the fixed trace plays again.
      const lh = labFromHash();
      setLabsOpen(lh.open);
      if (lh.open) {
        setActiveLabId(lh.id);
        const lab = labsRef.current.find((l) => l.id === lh.id);
        if (lab) loadLabStart(lab);
        else setLabScenario(null);
        return;
      }
      if (nextPage === "schedule") {
        const tp = topologyFromHash();
        if (topologyHash(tp) !== topologyHash(topologyRef.current) || tp.on !== topologyRef.current.on) {
          setTopology(tp);
        }
        const ck = checkpointFromHash();
        if (
          ck.on !== checkpointRef.current.on ||
          (ck.on && ck.borrowMean !== checkpointRef.current.borrowMean)
        ) {
          setCheckpoint(ck);
        }
        const next = scenarioFromHash();
        if (next !== scenarioRef.current) {
          // A new scenario is a new trace; the fetch places the cursor.
          stop();
          setScenario(next);
          return;
        }
      }
      const start = initialStepFromHash(traceRef.current);
      if (start !== null) {
        stop();
        setCursor(start);
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [stop, loadLabStart]);

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const kinds = anatomy
    ? ([...new Set(anatomy.regions.map((r) => r.kind))] as RegionKind[])
    : [];

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA Run:ai</h1>
        <nav className="nav">
          <button
            className={page === "schedule" && !labsOpen ? "active" : ""}
            onClick={() => {
              if (labsOpen) window.location.hash = "";
              setPage("schedule");
            }}
          >
            One day on the pool
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The pool and its projects
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Capabilities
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
          <button
            className={labsOpen && page === "schedule" ? "active nav-labs" : "nav-labs"}
            onClick={() => {
              const open = labsOpen && page === "schedule";
              window.location.hash = open ? "" : activeLabId ? `lab=${activeLabId}` : "labs";
            }}
          >
            Labs
          </button>
        </nav>
        {page === "schedule" && (
          <span className="sub">
            {state ? state.label : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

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
              // PoolView draws 105 x 75: the map plus margins and labels.
              stageAspect={105 / 75}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the trace page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PoolView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  gpus={state?.gpus}
                  projects={state?.projects}
                  jobs={state?.jobs}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace at {state.clock}: <strong>{state.label}</strong> ·
                      allocated {state.gpusAllocated} / {state.poolGpus} ·
                      borrowed {state.gpusBorrowed} · waiting{" "}
                      {state.jobsPending} · idle GPUs a waiting job would fit
                      on {state.gpusIdleWhileJobsWait} · guarantees violated{" "}
                      {state.guaranteesViolated} · lost{" "}
                      {state.lostGpuMinutes} GPU-min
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

      {page === "schedule" && (
        <>
          {labsOpen && (
            <LabPanel
              labs={labs}
              lab={activeLab}
              scenario={labScenario}
              explains={explains}
              idleNote="A pool with nothing submitted, or with its work stranded or thrown away, passes nothing."
              controls={
                labScenario && (
                  <LabControls
                    scenario={labScenario}
                    summary={runSummary}
                    policies={pool?.policies ?? []}
                    jobs={allJobs}
                    onChange={setLabScenario}
                  />
                )
              }
              onSelect={selectLab}
              onLoadStart={loadLabStart}
              onClose={() => {
                window.location.hash = "";
              }}
            />
          )}
          <div className="an-hero" hidden={labsOpen}>
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <PoolView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  gpus={state?.gpus}
                  projects={state?.projects}
                  jobs={state?.jobs}
                  clocks={
                    power.on && powerData && !labRun && scenario === DEFAULT_SCENARIO &&
                    !(liveTopology && topology.day !== "day")
                      ? Object.fromEntries(
                          (powerData.steps[cursor]?.workloads ?? []).map((w) => [w.id, w.phi]),
                        )
                      : undefined
                  }
                  stranded={
                    !!state && "gpusStrandedForGangs" in state &&
                    (state as TopologyState).gpusStrandedForGangs > 0
                  }
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state && pool && (
                <LedgerTable state={state} pool={pool} checkpointing={checkpointModel} />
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
                Highlighted blocks are the parts doing work at this step.
                The small squares in the four nodes are the 32 GPUs, coloured
                by the project whose workload holds them. A dashed, paler
                square is a GPU running over its project's quota: borrowed.
                An amber outline marks GPUs held by a workload that has been
                told to stop. Each project shows what it is running against
                its quota, and a workload that is waiting appears in the
                queue under its project. Click a block to pin what it is; the
                full map lives under The pool and its projects.
              </div>
              {!labRun && scenario === DEFAULT_SCENARIO && (
                <ThrashStrip initial={thrashFromHash(hashParams())} />
              )}
            </div>
          </div>

          <aside className="controls">
            <ScheduleControls
              labRun={labRun !== null}
              scenarios={labRun ? [] : scenarios}
              scenarioId={scenario}
              onScenario={chooseScenario}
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
            {!labRun && scenario === DEFAULT_SCENARIO && (
              <TopologyPanel
                choice={topology}
                model={topologyModel}
                state={
                  state && "placement" in state ? (state as TopologyState) : null
                }
                onChoose={chooseTopology}
              />
            )}
            {!labRun && scenario === DEFAULT_SCENARIO && !(liveTopology && topology.day !== "day") && (
              <PowerPanel
                on={power.on}
                budgetPct={power.budgetPct}
                policy={power.policy}
                budgets={BUDGET_CHOICES}
                policies={POWER_POLICIES}
                data={powerData}
                stepIndex={cursor}
                onToggle={(on) => setPower((p) => ({ ...p, on }))}
                onBudget={(budgetPct) => setPower((p) => ({ ...p, budgetPct }))}
                onPolicy={(policy) => setPower((p) => ({ ...p, policy }))}
              />
            )}
            {!labRun && scenario === DEFAULT_SCENARIO && (
              <CheckpointPanel
                on={checkpoint.on && !liveTopology}
                model={checkpointModel}
                choices={BORROW_MEAN_CHOICES}
                borrowMean={checkpoint.borrowMean}
                onToggle={(on) => chooseCheckpoint(on, checkpoint.borrowMean)}
                onBorrowMean={(mb) => chooseCheckpoint(true, mb)}
              />
            )}
            <ScheduleCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              labRun={labRun !== null}
            />
            {selectedRegion && (
              <section className="an-panel">
                <h2>{selectedRegion.label}</h2>
                <p className="an-desc">{selectedRegion.description}</p>
              </section>
            )}
            {anatomy && (
              <section className="legend an-panel">
                <h2>Blocks</h2>
                {kinds.map((k) => (
                  <span key={k}>
                    <i
                      style={{
                        background: KIND_SWATCH[k],
                        border: "1px solid var(--sm-edge)",
                      }}
                    />
                    {KIND_LABEL[k]}
                  </span>
                ))}
                {(pool?.projects ?? []).map((p) => (
                  <span key={p.id}>
                    <i style={{ background: PROJECT_COLOUR[p.id] }} />
                    GPU held by {p.name}
                  </span>
                ))}
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
