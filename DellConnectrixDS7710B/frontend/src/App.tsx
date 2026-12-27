import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchFabric, fetchScenarios, fetchTour } from "./api";
import { ScenarioPanel } from "./components/ScenarioPanel";
import { PathCheckTable } from "./components/PathCheckTable";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { FabricView } from "./components/FabricView";
import { FabricControls } from "./components/FabricControls";
import { FabricCounters } from "./components/FabricCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Arithmetic, FabricAnatomy, FabricState, ScenarioInfo } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "fabric" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "fabric";
}

const PAGE_HASH: Record<Page, string> = {
  fabric: "",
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

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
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
  // Which trace plays on the fabric page (#scenario=<id>); null is the default.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the fabric page keeps the chosen scenario in the URL.
    const want =
      page === "fabric" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<FabricAnatomy | null>(null);
  const [trace, setTrace] = useState<FabricState[]>([]);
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
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per trace: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace.
  const hashApplied = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<FabricState[]>([]);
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
  // The tour's cursor indexes the default trace, so it never sees a scenario.
  const liveScenario = page === "tour" ? null : scenario;
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchFabric(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic);
        setIntro({ title: po.introTitle, body: po.intro });
        const key = liveScenario ?? "";
        // The tour holds its own cursor; leave it alone there.
        if (hashApplied.current !== key && page !== "tour") {
          hashApplied.current = key;
          setCursor(initialStepFromHash(po.trace) ?? 0);
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  const pickScenario = (id: string | null) => {
    stop();
    setScenario(id);
    setCursor(0);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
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
      // Linger on long stages (the reload) so their real-world cost
      // is visible.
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
      if (pageFromHash() === "fabric") {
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
        <h1>Connectrix DS-7710B</h1>
        <nav className="nav">
          <button
            className={page === "fabric" ? "active" : ""}
            onClick={() => setPage("fabric")}
          >
            Two fabrics
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the SAN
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
        {page === "fabric" && (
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
              // FabricView draws the map plus margins and labels.
              stageAspect={105 / 75}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the fabric page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <FabricView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  state={state}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Fabric trace: <strong>{state.label}</strong> · hosts
                      without a path {state.hostsWithoutAPath} (one switch:{" "}
                      {state.hostsWithoutAPathOneSwitch}) · fewest paths{" "}
                      {state.minPathsPerLun} · ports {state.portsCabled} cabled,{" "}
                      {state.portsLicensed} licensed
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

      {page === "fabric" && (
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
                <FabricView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  state={state}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.pathChecks && <PathCheckTable rows={state.pathChecks} />}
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
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step.
                Blue cables are fabric A, gold cables fabric B; a dashed
                cable ends on a port that is offline. On each switch the
                first eight port cells are the base licence, the rest sit
                behind Ports on Demand; a lit cell is a port online.{" "}
                {scenario
                  ? "A lit port does not mean the host is zoned: watch the fewest paths per LUN and the path check."
                  : "Watch hosts without a path stay at zero while one switch with two cables per host would lose all seven."}{" "}
                Click a block to pin what it is; the full map lives under
                Inside the SAN.
              </div>
            </div>
          </div>

          <aside className="controls">
            <FabricControls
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
            <ScenarioPanel
              scenarios={scenarios}
              current={scenario}
              onPick={pickScenario}
            />
            <FabricCounters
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
