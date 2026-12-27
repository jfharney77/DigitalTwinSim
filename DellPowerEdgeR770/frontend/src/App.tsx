import { useCallback, useEffect, useRef, useState } from "react";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchPowerOn,
  fetchScenarios,
  fetchTour,
  fetchTraining,
} from "./api";
import type { MemoryBuild } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { NodeView } from "./components/NodeView";
import { PowerOnControls } from "./components/PowerOnControls";
import { PowerOnCounters } from "./components/PowerOnCounters";
import { LevelControl } from "./components/LevelControl";
import { ScenarioPicker } from "./components/ScenarioPicker";
import { CarriedTable } from "./components/CarriedTable";
import { TrainingPanel } from "./components/TrainingPanel";
import { TrustStrip } from "./components/TrustStrip";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { NodeAnatomy, PowerOnState, ScenarioInfo, TraceState, TrainingResponse } from "./types";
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

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> (alone or with either) picks a repair; all fall through
// pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function scenarioFromHash(): string {
  return hashParams().scenario ?? DEFAULT_SCENARIO;
}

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

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    // Coming back to the trace page keeps a chosen repair in the address.
    if (!onPage)
      window.location.hash =
        page === "poweron" && scenarioRef.current !== DEFAULT_SCENARIO
          ? `scenario=${scenarioRef.current}`
          : want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<NodeAnatomy | null>(null);
  const [trace, setTrace] = useState<TraceState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [training, setTraining] = useState<TrainingResponse | null>(null);
  // null until the reader picks one: the trace's own build.
  const [build, setBuild] = useState<MemoryBuild | null>(null);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back.
  const hashApplied = useRef<string | null>(null);
  // The tour is pinned to the power-on trace whatever the picker says.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  // So is the memory: the tour and the repairs play the default build.
  const liveBuild =
    page !== "tour" && scenario === DEFAULT_SCENARIO ? build : null;
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<TraceState[]>([]);
  traceRef.current = trace;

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
    let current = true;
    Promise.all([fetchAnatomy(), fetchPowerOn(liveScenario, liveBuild)])
      .then(([an, po]) => {
        if (!current) return;
        setError(null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        if (hashApplied.current !== liveScenario) {
          hashApplied.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else setCursor((c) => Math.min(c, po.trace.length - 1));
        }
      })
      .catch((e) => current && setError(String(e)));
    return () => {
      current = false;
    };
  }, [level, liveScenario, liveBuild]);

  useEffect(() => {
    fetchTraining()
      .then(setTraining)
      .catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  // A new scenario is a new trace: playback stops and starts from the top.
  const chooseScenario = (id: string) => {
    stop();
    setCursor(0);
    setScenario(id);
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO ? window.location.pathname + window.location.search : `#scenario=${id}`,
    );
  };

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
      // Linger on long stages (DDR5 memory training) so their
      // real-world cost is visible.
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
      setPage(pageFromHash());
      const next = scenarioFromHash();
      // Leaving for another page keeps the chosen repair.
      if (pageFromHash() === "poweron" && next !== scenarioRef.current) {
        stop();
        setCursor(0);
        setScenario(next);
        return;
      }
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

  const repair = scenario !== DEFAULT_SCENARIO;
  // The trust-gate strip draws the power-on trace only. Asked of the trace,
  // not the picker, which changes before the new trace arrives.
  const powerOnTrace =
    trace.length > 0 && trace.every((s) => s.carried === undefined)
      ? (trace as PowerOnState[])
      : null;
  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>PowerEdge R770</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Power-on
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the server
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
              // NodeView draws 105 x 55: the map plus margins and labels.
              stageAspect={105 / 55}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the power-on page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <NodeView
                  anatomy={anatomy}
                  active={stage.lit}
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
                      Power-on trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · DC-SCM {state.scmWatts} W ·
                      host {state.hostWatts} W · unverified host watts{" "}
                      {state.unverifiedHostWatts} · modules identified{" "}
                      {state.modulesIdentified}
                    </p>
                  )}
                  {powerOnTrace && state?.phase === "verify" && (
                    <p className="tour-trace">
                      The green line on the timeline below the map is this
                      moment. Every host watt is to the right of it.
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
          {tour && powerOnTrace && state?.phase === "verify" && (
            <TrustStrip trace={powerOnTrace} cursor={cursor} />
          )}
        </div>
      )}

      {page === "poweron" && (
        <>
          <div className="an-hero">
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
              <ScenarioPicker
                scenarios={scenarios}
                value={scenario}
                onChange={chooseScenario}
              />
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <NodeView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  failed={new Set(state?.failedRegions ?? [])}
                  pulled={new Set(state?.removedRegions ?? [])}
                  fitted={new Set(state?.fittedRegions ?? [])}
                />
              )}
              {powerOnTrace && <TrustStrip trace={powerOnTrace} cursor={cursor} />}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.carried && <CarriedTable carried={state.carried} />}
              <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={cursor} />
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {repair ? (
                <div className="mini an-hint">
                  Highlighted blocks have power at this step. A red dashed
                  edge is the failed part, an empty dashed slot is a part that
                  is out of the chassis, and a green edge is the replacement
                  going in. Watts, times and what a failed board does before
                  anyone touches it are illustrative.
                </div>
              ) : (
                <div className="mini an-hint">
                  Highlighted blocks are the parts with power at this step. The
                  faint outline is the host processor module (HPM): the board
                  with the processors and memory. The DC-SCM card that carries
                  iDRAC10 sits outside it, joined by one connector, the DC-SCI.
                  For the first four steps after AC only that card is awake: it
                  boots, verifies the host firmware and identifies the modules
                  while the HPM draws nothing. The order shown is this twin's
                  reading of Dell's design; watts and timings are illustrative.
                  Click a block to pin what it is; the full tour lives under
                  Guided tour.
                </div>
              )}
            </div>
          </div>

          <aside className="controls">
            <PowerOnControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              note={
                repair
                  ? "The repair is a fixed trace computed by the backend; Run only plays it back. Longer stages stay on screen longer."
                  : undefined
              }
            />
            {training && !repair && (
              <TrainingPanel
                training={training}
                build={
                  build ?? {
                    dimms: training.defaultDimms,
                    ranks: training.defaultRanks,
                    warm: false,
                  }
                }
                onChange={(b) => {
                  stop();
                  setBuild(b);
                }}
              />
            )}
            <PowerOnCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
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
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
