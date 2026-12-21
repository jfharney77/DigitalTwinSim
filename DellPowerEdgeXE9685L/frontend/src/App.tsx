import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { BASELINE, fetchAnatomy, fetchPowerOn, fetchScenarios, fetchTour } from "./api";
import { FeedOverlay } from "./components/FeedOverlay";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ChassisView } from "./components/ChassisView";
import { PowerOnControls } from "./components/PowerOnControls";
import { PowerOnCounters } from "./components/PowerOnCounters";
import { SharePanel } from "./components/SharePanel";
import { SupplyPanel } from "./components/SupplyPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { FlowLayer, FlowLegend } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  FeedRack,
  FeedState,
  PowerOnState,
  ScenarioInfo,
  RackArithmetic,
  ServerAnatomy,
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

// #step=N, #phase=<name> and #scenario=<id> deep-links, alone or combined
// (#scenario=feed-lost&step=2); all land on the default page.
function hashParams(): URLSearchParams {
  const h = window.location.hash.slice(1);
  return /^(step|phase|scenario)=/.test(h) ? new URLSearchParams(h) : new URLSearchParams();
}

function scenarioFromHash(): string {
  return hashParams().get("scenario") ?? BASELINE;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const params = hashParams();
  const step = params.get("step");
  if (step !== null && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = params.get("phase");
  if (phase !== null) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  // The tour is always the power-on trace.
  const activeScenario = page === "tour" ? BASELINE : scenario;
  // Which scenario the trace on screen belongs to; null until it arrives.
  const [loaded, setLoaded] = useState<string | null>(null);
  const [feedRack, setFeedRack] = useState<FeedRack | null>(null);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    // Coming back to the landing page keeps the chosen scenario in the URL.
    if (!onPage)
      window.location.hash =
        !want && scenarioRef.current !== BASELINE ? `scenario=${scenarioRef.current}` : want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<PowerOnState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [rack, setRack] = useState<RackArithmetic | null>(null);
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
  // Apply the #step=/#phase= deep-link only on the first load of a scenario's
  // trace; a reading-level refetch must not yank the cursor back.
  const hashApplied = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<PowerOnState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchPowerOn(activeScenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        if (stale) return;
        setError(null);
        setScenarios(sc);
        setLoaded(activeScenario);
        setFeedRack(po.feedRack ?? null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setRack(po.rack);
        setIntro({ title: po.introTitle, body: po.intro });
        if (hashApplied.current !== activeScenario) {
          hashApplied.current = activeScenario;
          stop();
          const s = initialStepFromHash(po.trace);
          // The two traces differ in length, so an old cursor is clamped.
          setCursor((c) => s ?? Math.min(c, po.trace.length - 1));
        }
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, activeScenario, stop]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      setCursor(0);
      // Picking again starts at the top, not at an earlier deep link's step.
      hashApplied.current = null;
      window.history.replaceState(null, "", id === BASELINE ? "#" : `#scenario=${id}`);
      setScenario(id);
    },
    [stop],
  );

  // A trace is shown only once it is the one asked for.
  const shown = loaded === activeScenario ? trace : [];
  const state = shown[cursor] ?? null;
  const feedState = state && "psusLive" in state ? (state as FeedState) : null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (GPU init and HBM training) so their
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
      if (pageFromHash() === "poweron") setScenario(scenarioFromHash());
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

  return (
    <div className="app dell">
      <header>
        <h1>PowerEdge XE9685L</h1>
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
              // ChassisView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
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
                <ChassisView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  flowing={(state?.coolantLpm ?? 0) > 0}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Power-on trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · liquid{" "}
                      {state.liquidWatts.toLocaleString("en-US")} W + air{" "}
                      {state.airWatts.toLocaleString("en-US")} W ={" "}
                      {state.powerWatts.toLocaleString("en-US")} W · fans{" "}
                      {state.fanPercent}%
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
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ChassisView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  flowing={(state?.coolantLpm ?? 0) > 0}
                  overlay={
                    <>
                      <FlowLayer
                        paths={anatomy.flowPaths}
                        state={state}
                        trace={trace}
                        offset={2.5}
                      />
                      {feedState && (
                        <FeedOverlay anatomy={anatomy} state={feedState} offset={2.5} />
                      )}
                    </>
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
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
              <SharePanel />
              <SupplyPanel />
              <div className="mini an-hint">
                Highlighted blocks are the parts drawing power at this step.
                The dashed box between the coolant supply and return is the
                liquid loop's reach: the processors, GPUs and NVLink
                switches inside it have cold plates, and their heat leaves
                in liquid. Everything outside it is cooled by the fans.
                The telemetry adds the two up on every step, and they
                always equal the server's power. Coolant flows before any
                GPU draws a watt; that order, and the fuse coming before
                the NICs, are how this trace tells the story, not
                documented interlocks. Click a block to pin what it is; the
                full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            {scenarios.length > 1 && (
              <section className="an-panel scenario-picker">
                <h2>Scenario</h2>
                <div className="btnrow">
                  {scenarios.map((sc) => (
                    <button
                      key={sc.id}
                      className={sc.id === scenario ? "active primary" : ""}
                      aria-pressed={sc.id === scenario}
                      onClick={() => chooseScenario(sc.id)}
                    >
                      {sc.name}
                    </button>
                  ))}
                </div>
                <p className="mini">{scenarios.find((sc) => sc.id === scenario)?.summary}</p>
              </section>
            )}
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
            />
            <PowerOnCounters
              state={state}
              rack={rack}
              feedRack={feedState ? feedRack : null}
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
