import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  POWER_SCENARIO,
  SCENARIO_IDS,
  fetchAnatomy,
  fetchRepartition,
  fetchSlice,
  fetchScenarios,
  fetchTour,
  runSlice,
} from "./api";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { GpuView, WallLegend } from "./components/GpuView";
import { SliceControls } from "./components/SliceControls";
import { PlanPanel } from "./components/PlanPanel";
import { RepartitionPanel } from "./components/RepartitionPanel";
import { SliceCounters } from "./components/SliceCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Explain,
  GpuAnatomy,
  RepartitionResponse,
  RunResponse,
  RunSummary,
  Scenario,
  ScenarioInfo,
  SliceState,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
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
// All of them fall through pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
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
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in the
    // address, so the link still names what is on screen.
    const want =
      page === "poweron" && scenarioRef.current !== DEFAULT_SCENARIO
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = PAGE_HASH[page]
      ? h.startsWith(`#${PAGE_HASH[page]}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<GpuAnatomy | null>(null);
  const [trace, setTrace] = useState<SliceState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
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

  // Repartition or wait (DCI-134): its own data, not the trace's. The
  // saturate step shows one sentence of it; the panel below shows the rest.
  const [repartition, setRepartition] = useState<RepartitionResponse | null>(null);
  useEffect(() => {
    let stale = false;
    fetchRepartition()
      .then((r) => !stale && setRepartition(r))
      .catch(() => !stale && setRepartition(null));
    return () => {
      stale = true;
    };
  }, [level]);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace
  // and starts from its own first step (or the step its link names).
  const appliedFor = useRef<string | null>(null);
  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  // While a lab is open the trace below is the reader's own partition, run
  // by the backend's engine (POST /api/slice), not the fixed one.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labScenario, setLabScenario] = useState<Scenario | null>(null);
  const [runSummary, setRunSummary] = useState<RunSummary | null>(null);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const labRun = labsOpen && page !== "tour" ? labScenario : null;
  const labKey = labRun ? JSON.stringify(labRun) : "";
  const playedLabKey = useRef("");
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<SliceState[]>([]);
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
        id === DEFAULT_SCENARIO
          ? window.location.pathname + window.location.search
          : `#scenario=${id}`,
      );
      setScenario(id);
    },
    [stop],
  );

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let stale = false;
    Promise.all([
      fetchAnatomy(),
      labRun ? runSlice(labRun) : fetchSlice(liveScenario),
    ])
      .then(([an, po]) => {
        if (stale) return;
        const ran = "summary" in po ? (po as RunResponse) : null;
        setRunSummary(ran ? ran.summary : null);
        // A lab run redraws the map for its own partition.
        setAnatomy(ran ? ran.anatomy : an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        if (labKey) {
          // A new lab scenario is a new trace: show its serving step. A
          // reading-level refetch of the same scenario leaves the cursor.
          if (playedLabKey.current !== labKey) {
            stop();
            setCursor(po.trace.length - 1);
          }
          playedLabKey.current = labKey;
          appliedFor.current = "";
          return;
        }
        if (playedLabKey.current) {
          // Back from a lab to the fixed trace: start it from the top.
          playedLabKey.current = "";
          stop();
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
  }, [level, liveScenario, labKey]);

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
      // Linger on the long stage (the saturated instance) so its cost is
      // visible.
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
      if (nextPage === "poweron") {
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

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA Multi-Instance GPU</h1>
        <nav className="nav">
          <button
            className={page === "poweron" && !labsOpen ? "active" : ""}
            onClick={() => {
              if (labsOpen) window.location.hash = "";
              setPage("poweron");
            }}
          >
            Four instances
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the GPU
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Profiles &amp; options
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
            className={labsOpen && page === "poweron" ? "active nav-labs" : "nav-labs"}
            onClick={() => {
              const open = labsOpen && page === "poweron";
              window.location.hash = open ? "" : activeLabId ? `lab=${activeLabId}` : "labs";
            }}
          >
            Labs
          </button>
        </nav>
        {page === "poweron" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : "—"}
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
              // GpuView draws 105 x 67: the map plus margins and labels.
              stageAspect={105 / 67}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the landing page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <GpuView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  instancePhases={state?.instancePhases}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · memory slices{" "}
                      {state.memorySlicesAllocated} / 8 · neighbours disturbed{" "}
                      {state.neighboursDisturbed} (time-slicing{" "}
                      {state.cfNeighboursDisturbed}) · idle capacity stranded{" "}
                      {state.idleCapacityStrandedPercent}%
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

      {page === "poweron" && (
        <>
          {labsOpen && (
            <LabPanel
              labs={labs}
              lab={activeLab}
              scenario={labScenario}
              explains={explains}
              idleNote="A GPU nobody asks anything of, or a tenant with no instance it fits in, passes nothing."
              controls={
                labScenario && (
                  <LabControls
                    scenario={labScenario}
                    summary={runSummary}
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
            <button
              className="poweron-plan-link"
              onClick={() => {
                window.location.hash = "plan";
              }}
            >
              Try a layout
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <GpuView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  instancePhases={state?.instancePhases}
                  demandUnits={state?.demandUnits}
                  deliveredUnits={state?.deliveredUnits}
                  cfDeliveredUnits={state?.cfDeliveredUnits}
                  clockFactor={state?.clockFactor}
                  lostUnits={state?.lostUnits}
                  powerShare={
                    state?.powerCapWatts
                      ? Math.min(1, state.gpuWatts / state.powerCapWatts)
                      : undefined
                  }
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.phase === "saturate" && !labRun && scenario === DEFAULT_SCENARIO && repartition && (
                <div className="poweron-desc repart-note">
                  {repartition.saturateNote}{" "}
                  <a href="#repartition">{repartition.title}</a>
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
                Highlighted blocks are the parts in use at this step. Each GPU
                instance is a lane with its own state: its SM slices, cache
                banks, memory slices and engines. The tall strips on the left
                cross every lane and are what all four share: the host link,
                the power delivery and the heat sink.{" "}
                {labRun
                  ? "An instance asked for more than its size is tagged full, and when the busiest tenant faults its lane is outlined in red; the other lanes do not change either time."
                  : scenario === POWER_SCENARIO
                    ? "The strip on the power block is the GPU's draw against its one cap. When the cap binds, the red striped end of each lane is the work the lower clock took."
                    : "When instance 2 saturates, its lane is tagged full and the others do not change; when it faults, its lane is outlined in red and the others still do not change."}{" "}
In each SM block, one cell per SM slice fills to the work
                the instance delivers. Idle cells are hatched while another
                instance has work waiting, a red bar that stops at a wall is
                work queued behind the instance's own slices, and the dashed
                outline is what the same demand would get under time-slicing.
                The telemetry shows the time-slicing figure beside each number. Click a block to
                pin what it is; the full tour lives under Guided tour.
              </div>
            </div>
            {/* The placement planner: its own data, not the trace's. */}
            {!labsOpen && <PlanPanel />}
            {/* Repartition or wait: what to do about the saturate step's queue. */}
            {!labsOpen && <RepartitionPanel data={repartition} />}
          </div>

          <aside className="controls">
            <SliceControls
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
            <SliceCounters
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
              <section className="an-panel">
                <Legend
                  regions={anatomy?.regions ?? []}
                  kindLabel={(k) => (KIND_LABEL as Record<string, string>)[k] ?? k}
                />
                <WallLegend power={!labRun && scenario === POWER_SCENARIO} />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
