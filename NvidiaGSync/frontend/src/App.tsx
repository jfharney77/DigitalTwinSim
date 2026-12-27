import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchFrames,
  fetchScenarios,
  fetchTour,
  runFrames,
} from "./api";
import type { Explain, RunResponse, Scenario, ScenarioInfo } from "./types";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { BlurStrip } from "./components/BlurStrip";
import { OverdriveStrip } from "./components/OverdriveStrip";
import { LcResponseStrip } from "./components/LcResponseStrip";
import { SettleStrip } from "./components/SettleStrip";
import { ChainView } from "./components/ChainView";
import { FrameControls } from "./components/FrameControls";
import { FrameCounters, Lanes } from "./components/FrameCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  ChainAnatomy,
  FixedRefreshRow,
  FramesState,
  } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "frames" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "frames";
}

const PAGE_HASH: Record<Page, string> = {
  frames: "",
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

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
// All of them fall through pageFromHash() and land on the trace page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [DEFAULT_SCENARIO, "below-the-floor", "blur-cliff"];

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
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
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) {
      // Coming back to the trace page keeps a chosen failure scenario in
      // the address bar, so the link stays shareable.
      window.location.hash =
        page === "frames" && scenario !== DEFAULT_SCENARIO
          ? `scenario=${scenario}`
          : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ChainAnatomy | null>(null);
  const [trace, setTrace] = useState<FramesState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [model, setModel] = useState<{
    maxHz: number;
    minHz: number;
    table: FixedRefreshRow[];
    scanTicks: number;
  }>({ maxHz: 360, minHz: 48, table: [], scanTicks: 0 });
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  // While a lab is open the trace below is the reader's own scenario, run by
  // the backend's engine (POST /api/frames), not the fixed one.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labScenario, setLabScenario] = useState<Scenario | null>(null);
  const [runInfo, setRunInfo] = useState<RunResponse | null>(null);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const labRun = labsOpen && page !== "tour" ? labScenario : null;
  const labKey = labRun ? JSON.stringify(labRun) : "";
  const playedLabKey = useRef("");
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<FramesState[]>([]);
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
    let stale = false;
    Promise.all([
      fetchAnatomy(),
      labRun ? runFrames(labRun) : fetchFrames(liveScenario),
    ])
      .then(([an, po]) => {
        if (stale) return;
        setRunInfo("summary" in po ? (po as RunResponse) : null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setModel({
          maxHz: po.maxRefreshHz,
          minHz: po.minRefreshHz,
          table: po.fixedRefreshTable,
          scanTicks: po.scanTicks,
        });
        if (labKey) {
          // A new lab scenario is a new trace: show its closing totals. A
          // reading-level refetch of the same scenario leaves the cursor.
          if (playedLabKey.current !== labKey) {
            stop();
            setCursor(po.trace.length - 1);
          }
          playedLabKey.current = labKey;
          appliedFor.current = null;
          loadedOnce.current = true;
          return;
        }
        if (playedLabKey.current) {
          // Back from a lab to the fixed trace: start it from the top.
          playedLabKey.current = "";
          appliedFor.current = null;
        }
        if (appliedFor.current !== liveScenario) {
          // Once per scenario: a reading-level refetch must not yank the
          // cursor back, but a new scenario is a new trace and starts from
          // the hash's step, or from zero.
          const start = initialStepFromHash(po.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(start ?? 0);
          } else if (start !== null) {
            setCursor(start);
          }
          appliedFor.current = liveScenario;
          loadedOnce.current = true;
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario, stop, labKey]);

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
      .catch(() => setScenarios([])); // no picker; the default trace still plays
  }, [level]);

  // The picker: a new scenario is a new trace, so playback stops and the
  // cursor returns to the first step (the fetch effect above does both).
  const chooseScenario = useCallback((id: string) => {
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO
        ? window.location.pathname + window.location.search
        : `#scenario=${id}`,
    );
    appliedFor.current = null;
    setScenario(id);
  }, []);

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
      // Linger on the slow stage (frames below the panel's minimum refresh)
      // so its cost is visible.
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
      if (pageFromHash() === "frames") {
        const nextScenario = scenarioFromHash();
        if (nextScenario !== scenarioRef.current) {
          // A different trace: the fetch effect places the cursor once it
          // has the right steps to place it in.
          appliedFor.current = null;
          setScenario(nextScenario);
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
        <h1>NVIDIA G-SYNC</h1>
        <nav className="nav">
          <button
            className={page === "frames" && !labsOpen ? "active" : ""}
            onClick={() => {
              if (labsOpen) window.location.hash = "";
              setPage("frames");
            }}
          >
            The frames
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The signal chain
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Forms &amp; settings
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
            className={labsOpen && page === "frames" ? "active nav-labs" : "nav-labs"}
            onClick={() => {
              const open = labsOpen && page === "frames";
              window.location.hash = open ? "" : activeLabId ? `lab=${activeLabId}` : "labs";
            }}
          >
            Labs
          </button>
        </nav>
        {page === "frames" && (
          <span className="sub">
            {state
              ? `${state.label} · in range: ${state.tornFrames} torn, ${state.msWaitedForRefresh} ms waited`
              : "—"}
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
              // ChainView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the frames page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ChainView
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
                      Frame trace: <strong>{state.label}</strong> · in
                      range, variable refresh: {state.tornFrames} torn,{" "}
                      {state.msWaitedForRefresh} ms waited · fixed refresh so
                      far: {state.fixedTearing.tornFrames} torn or{" "}
                      {state.fixedVsync.msWaited.toFixed(1)} ms waited ·
                      repeat scans {state.repeatedScans} (frame times
                      illustrative)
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

      {page === "frames" && (
        <>
          {labsOpen && (
            <LabPanel
              labs={labs}
              lab={activeLab}
              scenario={labScenario}
              explains={explains}
              idleNote="A run with no frames, or one capped to a crawl, passes nothing."
              controls={
                labScenario && (
                  <LabControls
                    scenario={labScenario}
                    run={runInfo}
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
              className="primary day-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ChainView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state && (
                <>
                  <Lanes frames={state.frames} />
                  <div className="mini">
                    This step&apos;s frames, three ways, on one time scale.
                    Each bar is one frame, as long as it took to render. Red
                    bars tore, with a line where the scan had got to. Amber is
                    time a finished frame waited for the display. Dots are
                    repeat scans of the previous frame.
                  </div>
                </>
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
              {state && <BlurStrip state={state} trace={trace} />}
              {state && !labRun && <OverdriveStrip state={state} scenario={scenario} />}
              {state && !labRun && <LcResponseStrip />}
              {state && !labRun && <SettleStrip state={state} scenario={scenario} />}
              <div className="mini an-hint">
                The map reads left to right: computer, cable, monitor. Lit
                blocks are carrying this step&apos;s frames. The block marked
                scan trigger is the only one that starts a scan-out, and it is
                on the GPU&apos;s side of the cable. The dashed block is the
                dedicated module of 2013, which no step lights. The driver
                settings light on the two steps outside the panel&apos;s
                range, and the backlight on the Pulsar step. Click a block to
                pin what it is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <FrameControls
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
            <FrameCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              maxHz={model.maxHz}
              minHz={model.minHz}
              table={model.table}
              scanTicks={model.scanTicks}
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
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
