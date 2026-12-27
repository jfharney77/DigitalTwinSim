import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchBringUp, fetchScenarios, fetchTour } from "./api";
import { BranchBars, BranchPanel } from "./components/BranchPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { RackView } from "./components/RackView";
import { dwellProgress as dwellProgressOf } from "./coolantPaint";
import { BringUpControls } from "./components/BringUpControls";
import { BringUpCounters } from "./components/BringUpCounters";
import { LevelControl } from "./components/LevelControl";
import { FlowLossContext, FlowLossHeadline, useFlowLoss } from "./components/FlowLossPanel";
import { ThemeToggle } from "@twinsim/twin-ui";
import { FlowLayer, FlowLegend } from "@twinsim/twin-ui";
import { TraceViz, TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Arithmetic, RackAnatomy, RackState, Scenario } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "bringup" | "branches" | "anatomy" | "components" | "usecases" | "tour";

const HEALTHY = "healthy";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#branches")) return "branches";
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "bringup";
}

const PAGE_HASH: Record<Page, string> = {
  bringup: "",
  branches: "branches",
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

// #step=N and #phase=<name> start playback at a chosen step, and
// #scenario=<id> picks the trace; they compose with "&". All of them fall
// through pageFromHash() and land on the default page.
function hashPart(key: "scenario" | "step" | "phase"): string | null {
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const [k, v] = part.split("=");
    if (k === key && /^[a-z0-9_-]+$/i.test(v ?? "")) return v;
  }
  return null;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const step = hashPart("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = hashPart("phase");
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(branches|anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<RackAnatomy | null>(null);
  const [trace, setTrace] = useState<RackState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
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
  // Which trace is playing. The hash is the source of truth; the picker only
  // rewrites it.
  const [scenario, setScenario] = useState(() => hashPart("scenario") ?? HEALTHY);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const level = useLevel();
  const flowLoss = useFlowLoss(scenario === "flow-lost");

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // How far through the current state's dwell playback is, 0..1. It is 1
  // whenever nobody is dwelling (stepped by hand, paused, a tour's cursor), so
  // the map then draws the step's end state.
  const dwellTotal = useRef(0);
  const [dwellProgress, setDwellProgress] = useState(1);
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const cursorRef = useRef(0);
  const traceRef = useRef<RackState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    dwell.current = 0;
    dwellTotal.current = 0;
    setDwellProgress(1);
    setRunning(false);
  }, []);

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchBringUp(scenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        setScenarios(sc);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        // A scenario id the backend does not know (a mistyped deep link).
        if (scenario !== HEALTHY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${scenario}". Showing the healthy bring-up.`);
          setScenario(HEALTHY);
          return;
        }
        setError(String(e));
      });
  }, [level, scenario]);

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
  cursorRef.current = cursor;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    dwellTotal.current = 0;
    setDwellProgress(1);
    const tick = () => {
      // Linger on long stages (the flood and purge) so their real-world cost
      // is visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        setDwellProgress(dwellProgressOf(dwellTotal.current, dwell.current));
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= trace.length - 1) {
          stop();
          return trace.length - 1;
        }
        dwell.current = Math.min(trace[next]?.cycleCost ?? 1, MAX_DWELL);
        dwellTotal.current = dwell.current;
        return next;
      });
      // The state just arrived at: its first tick of the dwell. Read the
      // total from the trace here, not from the updater above, which React
      // may run later.
      const arrived = Math.min(cursorRef.current + 1, trace.length - 1);
      const total = Math.min(trace[arrived]?.cycleCost ?? 1, MAX_DWELL);
      setDwellProgress(arrived >= trace.length - 1 ? 1 : dwellProgressOf(total, total));
      cursorRef.current = arrived;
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
      const wanted = hashPart("scenario") ?? HEALTHY;
      if (wanted !== scenario) {
        // A new trace: start from the top (or the step the hash names) once
        // it has been fetched.
        stop();
        setNotice(null);
        setCursor(0);
        hashApplied.current = false;
        setScenario(wanted);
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
  }, [scenario, stop]);

  // The tour is written against the healthy trace.
  useEffect(() => {
    if (page === "tour" && scenario !== HEALTHY) {
      stop();
      setScenario(HEALTHY);
    }
  }, [page, scenario, stop]);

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
        <h1>PowerSwitch SN6600-LD</h1>
        <nav className="nav">
          <button
            className={page === "bringup" ? "active" : ""}
            onClick={() => setPage("bringup")}
          >
            Bring-up
          </button>
          <button
            className={page === "branches" ? "active" : ""}
            onClick={() => setPage("branches")}
          >
            One starved switch
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the rack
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
        {page === "bringup" && (
          <span className="sub">
            {state ? state.label : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "branches" && <BranchPanel />}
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
              // RackView draws 105 x 89: the map plus margins and labels.
              stageAspect={105 / 89}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the bring-up page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <RackView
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
                      Bring-up trace: <strong>{state.label}</strong> · flow{" "}
                      {state.flowLpm.toFixed(1)} l/min · liquid{" "}
                      {state.liquidWatts.toLocaleString("en-US")} W · air{" "}
                      {state.airWatts} W · fans {state.fansInRack} · links{" "}
                      {state.linksUp.toLocaleString("en-US")}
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

      {page === "bringup" && (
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
              {notice && <div className="mini an-error">{notice}</div>}
              {scenarios.length > 1 && (
                <div className="scenario-picker">
                  <div className="btnrow">
                    {scenarios.map((s) => (
                      <button
                        key={s.id}
                        className={s.id === scenario ? "primary" : ""}
                        aria-pressed={s.id === scenario}
                        onClick={() => {
                          window.location.hash = s.id === HEALTHY ? "" : `scenario=${s.id}`;
                        }}
                      >
                        {s.name}
                      </button>
                    ))}
                  </div>
                  <p>{scenarios.find((s) => s.id === scenario)?.summary}</p>
                </div>
              )}
              {scenario === "flow-lost" && <FlowLossHeadline {...flowLoss} />}
              {anatomy && (
                <RackView
                  anatomy={anatomy}
                  stopped={state?.secondsSinceFlowLost != null}
                  coolant={
                    state
                      ? {
                          phase: state.phase,
                          riseC: state.coolantRiseC,
                          branchRiseC: state.branchRiseC,
                          liquidWatts: state.liquidWatts,
                          flowLpm: state.flowLpm,
                          flooded: state.switchesFlooded,
                          dwellProgress,
                        }
                      : undefined
                  }
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  overlay={
                    <FlowLayer
                      paths={anatomy.flowPaths}
                      state={state}
                      trace={trace}
                      offset={2.5}
                    />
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
              {state?.branchFlowLpm && state.branchRiseC && (
                <BranchBars
                  flows={state.branchFlowLpm}
                  rises={state.branchRiseC}
                  rackFlowLpm={state.flowLpm}
                  mixedRiseC={state.coolantRiseC}
                />
              )}
              {scenario === "flow-lost" && <FlowLossContext data={flowLoss.data} />}
              <TraceHeroCounters
                specs={viz?.heroCounters}
                trace={trace}
                cursor={cursor}
              />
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
                Highlighted blocks are the parts doing work at this step. The
                first four steps are plumbing: the pipes turn blue when
                coolant is moving, and the busbar stays dark. While the fill
                step plays, the blue front climbs the supply manifold and
                enters the switches from the bottom up; that order is this
                page's illustration, since neither NVIDIA nor Dell publishes
                a fill sequence. Once the switches draw power, the line
                across each switch and the return manifold are coloured by
                the step's coolant rise, and the bar on the right marks it
                on a scale of 0 to 12 K. The rise is this page's estimate
                from NVIDIA's flow and watts and a 30% propylene glycol
                property table. Only
                after flow is verified does the bar across the top go live,
                and the cages at the bottom left, the links, light last.
                Watch two rows of the telemetry: heat to air and fans in
                the switches both stay at zero on every step. Click a block
                to pin what it is; the full map lives under Inside the
                rack.
              </div>
            </div>
          </div>

          <aside className="controls">
            <BringUpControls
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
            <BringUpCounters
              state={state}
              arithmetic={arithmetic}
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
