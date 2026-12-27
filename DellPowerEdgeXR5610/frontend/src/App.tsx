import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { BASELINE, fetchAnatomy, fetchOrder, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { PopulateControls } from "./components/OrderControls";
import { OrderCounters } from "./components/OrderCounters";
import { BuildTable } from "./components/BuildTable";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BuildRow,
  OrderState,
  PartLine,
  RegionLine,
  ScenarioInfo,
  ServerAnatomy,
  SupplyRow,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "populate" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "populate";
}

const PAGE_HASH: Record<Page, string> = {
  populate: "",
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

// The order page's hash is a list of key=value pairs: #step=N, #phase=<name>,
// #scenario=<id>, and combinations such as #scenario=psu-fail&step=7.
function hashParams(): URLSearchParams {
  const h = window.location.hash.replace(/^#/, "");
  return /^(step|phase|scenario)=/.test(h) ? new URLSearchParams(h) : new URLSearchParams();
}

function scenarioFromHash(): string {
  return hashParams().get("scenario") ?? BASELINE;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  const step = p.get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = p.get("phase");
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
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<OrderState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [builds, setBuilds] = useState<BuildRow[]>([]);
  const [parts, setParts] = useState<PartLine[]>([]);
  const [regionLines, setRegionLines] = useState<RegionLine[]>([]);
  const [altitudeCase, setAltitudeCase] = useState<string[]>([]);
  const [openQuestions, setOpenQuestions] = useState<string[]>([]);
  // The map's chassis toggle: redraws the same parts' lines for the other
  // chassis. It never changes the order, which is fixed at step 1.
  const [mapChassis, setMapChassis] = useState<"front" | "rear" | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [supplyRows, setSupplyRows] = useState<SupplyRow[]>([]);
  // The tour narrates the default order, so it always plays that trace.
  const activeScenario = page === "tour" ? BASELINE : scenario;
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<OrderState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchOrder(activeScenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        setAnatomy(an);
        setScenarios(sc);
        setSupplyRows(po.supplyRows ?? []);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setBuilds(po.builds ?? []);
        setParts(po.parts ?? []);
        setRegionLines(po.regionLines ?? []);
        setAltitudeCase(po.altitudeCase ?? []);
        setOpenQuestions(po.openQuestions ?? []);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, activeScenario]);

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
  const orderedChassis = (trace.find((t) => t.chassisChosen)?.chassis ?? "front") as "front" | "rear";
  const shownChassis = mapChassis ?? orderedChassis;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the builds that carry the lesson (every slot full).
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

  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      hashApplied.current = true;
      setScenario(id);
      setCursor(0);
      setMapChassis(null);
      window.history.replaceState(null, "", id === BASELINE ? "#" : `#scenario=${id}`);
    },
    [stop],
  );

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      if (pageFromHash() === "populate") setScenario(scenarioFromHash());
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
        <h1>PowerEdge XR5610</h1>
        <nav className="nav">
          <button
            className={page === "populate" ? "active" : ""}
            onClick={() => setPage("populate")}
          >
            The order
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
        {page === "populate" && (
          <span className="sub">
            {state
              ? `${state.label} · line ${state.chassisChosen ? `${state.ceilingNowC ?? state.ceilingC} °C` : "not set"} · ${state.partsRunningAboveTheirLine} over`
              : ""}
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
              // ServerView draws 117 x 69: the map plus margins and labels.
              stageAspect={117 / 69}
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
                <ServerView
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
                      Trace: <strong>{state.label}</strong> ·{" "}
                      inlet {state.ambientC} °C · line{" "}
                      {state.chassisChosen ? `${state.ceilingC} °C` : "not set"} ·
                      parts over their line {state.partsRunningAboveTheirLine}{" "}
                      (Dell&apos;s tables, not a measurement)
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

      {page === "populate" && (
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
                <>
                  <ServerView
                    anatomy={anatomy}
                    active={new Set(state?.activeRegions ?? [])}
                    selected={regionId}
                    onSelect={setRegionId}
                    chassis={shownChassis}
                    lines={Object.fromEntries(
                      regionLines.map((l) => [
                        l.regionId,
                        // With a supply out, the surviving bay is ringed
                        // with the line in force.
                        state?.failedSupply && l.regionId.startsWith("psu-")
                          ? state.ceilingNowC ?? null
                          : shownChassis === "front" ? l.frontC : l.rearC,
                      ]),
                    )}
                    failed={state?.failedSupply}
                    ceilingNow={state?.ceilingNowC}
                  />
                  <div className="xr-toggle" role="group" aria-label="Chassis drawn on the map">
                    <span className="mini">Lines drawn for:</span>
                    {(["front", "rear"] as const).map((c) => (
                      <button
                        key={c}
                        className={shownChassis === c ? "active" : ""}
                        aria-pressed={shownChassis === c}
                        onClick={() => setMapChassis(c)}
                      >
                        {c === "front" ? "Front accessed" : "Rear accessed"}
                        {orderedChassis === c ? " (ordered)" : ""}
                      </button>
                    ))}
                  </div>
                </>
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
                Highlighted blocks carry this step&apos;s story. Rings show
                the build&apos;s line in each region for the chassis picked
                below; the toggle redraws the same parts for the other
                chassis and does not change the order. Click a block to pin
                what it is; the full tour lives under Guided tour.
              </div>
            </div>
            <BuildTable supplyRows={supplyRows} builds={builds} parts={parts} altitudeCase={altitudeCase} openQuestions={openQuestions} />
          </div>

          <aside className="controls">
            <PopulateControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? ""}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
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
            <OrderCounters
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
