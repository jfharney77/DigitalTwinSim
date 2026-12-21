import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchAirflow, fetchScenarios, fetchTour, SESSION } from "./api";
import { ScenarioPicker, SymptomTable } from "./components/ClogPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { FanCurvePage } from "./components/FanCurvePage";
import { SupplyPage } from "./components/SupplyPage";
import { TowerView } from "./components/TowerView";
import { AirflowControls } from "./components/AirflowControls";
import { AirflowCounters, LayoutTable } from "./components/AirflowCounters";
import { LevelControl } from "./components/LevelControl";
import { FlowLayer, FlowLegend, ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { AirflowState, LayoutRow, Scenario, SymptomRow, TowerAnatomy } from "./types";
import { layoutBalance } from "./airGlyphs";
import { Legend } from "@twinsim/twin-ui";

// Seven intakes at full speed in the backend's illustrative model
// (engine.FULL_SPEED_CFM); used only to scale the arrows.
const FULL_SPEED_CFM = 480;

const LAYOUT_CHIP: Record<string, string> = {
  "as-built": "As built",
  "add-rear-fan": "Plus a rear fan",
  flipped: "Top and bottom flipped",
};

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "airflow" | "anatomy" | "components" | "usecases" | "tour" | "fancurves" | "supply";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#fancurves")) return "fancurves";
  if (h.startsWith("#supply")) return "supply";
  return "airflow";
}

const PAGE_HASH: Record<Page, string> = {
  airflow: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  fancurves: "fancurves",
  supply: "supply",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> picks the trace (the two combine: #scenario=<id>&phase=half);
// all fall through pageFromHash() and land on the default page.
function hashPart(key: "scenario" | "step" | "phase"): string | null {
  const m = window.location.hash.match(new RegExp(`(?:^#|&)${key}=([a-z0-9_-]+)`, "i"));
  return m ? m[1] : null;
}
const scenarioFromHash = () => hashPart("scenario") ?? SESSION;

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
      : !/^#(anatomy|components|usecases|tour|fancurves|supply)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<TowerAnatomy | null>(null);
  const [trace, setTrace] = useState<AirflowState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [layoutRows, setLayoutRows] = useState<LayoutRow[]>([]);
  // A fan layout picked above the map: a what-if at full speed. Null follows
  // the trace, and playback returns to it.
  const [picked, setPicked] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();
  const [scenario, setScenario] = useState(scenarioFromHash);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [symptoms, setSymptoms] = useState<SymptomRow[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  // The tour's beats are pinned to the session trace, whatever was picked.
  const traceScenario = page === "tour" ? SESSION : scenario;

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Which scenario's trace is loaded: the #step=/#phase= deep-link applies when
  // a different one arrives, so a reading-level refetch keeps the cursor.
  const loaded = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<AirflowState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The trace is pure data from the backend engine; fetch it once per scenario
  // and play it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchAirflow(traceScenario), fetchScenarios()])
      .then(([an, po, list]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setLayoutRows(po.layouts);
        setIntro({ title: po.introTitle, body: po.intro });
        setSymptoms(po.symptoms ?? []);
        setScenarios(list);
        if (loaded.current !== traceScenario) {
          stop();
          setPicked(null);
          // On first load, and in the tour (which drives the cursor itself),
          // only an explicit deep link moves it.
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else if (loaded.current !== null && !window.location.hash.startsWith("#tour")) setCursor(0);
          loaded.current = traceScenario;
        }
      })
      .catch((e) => {
        if (stale) return;
        // A scenario id the backend does not know (a mistyped deep link).
        if (traceScenario !== SESSION && String(e).includes("404")) {
          setNotice(`There is no scenario called "${traceScenario}". Showing the normal session.`);
          setScenario(SESSION);
        } else setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, traceScenario]);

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
    setPicked(null);
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the heat soak) so their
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
    setPicked(null);
    setCursor((c) => Math.min(c + 1, trace.length - 1));
  }, [trace, stop]);

  const reset = useCallback(() => {
    stop();
    setPicked(null);
    setCursor(0);
  }, [stop]);

  useEffect(() => setPicked(null), [cursor]);

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const wanted = scenarioFromHash();
      setScenario(wanted);
      // Another scenario: the fetch applies the step once its trace is here.
      const start = wanted === loaded.current ? initialStepFromHash(traceRef.current) : null;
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

  const clogging = traceScenario !== SESSION;
  const pickScenario = (id: string) => {
    setNotice(null);
    window.location.hash = id === SESSION ? "" : `scenario=${id}`;
  };

  const pickedRow = layoutRows.find((r) => r.id === picked) ?? null;
  // What the map draws: the picked layout's full-speed balance, or this step.
  const air = pickedRow
    ? layoutBalance(pickedRow)
    : state && {
        layout: undefined,
        banks: [
          { id: "fans-front", cfm: state.frontCfm },
          { id: "fans-bottom", cfm: state.bottomCfm },
          { id: "fans-top", cfm: state.topCfm },
        ],
        rear: state.rearVentCfm,
        slot: state.slotVentCfm,
        fanOut: 0,
        pa: state.pressurePa,
        unfiltered: state.unfilteredIntakeCfm,
      };

  return (
    <div className="app dell">
      <header>
        <h1>Alienware Area-51 Desktop</h1>
        <nav className="nav">
          <button
            className={page === "airflow" ? "active" : ""}
            onClick={() => setPage("airflow")}
          >
            Airflow
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the case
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
            className={page === "fancurves" ? "active" : ""}
            onClick={() => setPage("fancurves")}
          >
            Fan curves
          </button>
          <button
            className={page === "supply" ? "active" : ""}
            onClick={() => setPage("supply")}
          >
            Power supply
          </button>
          <button
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {page === "airflow" && (
          <span className="sub">
            {state ? (clogging ? state.label : `${state.label} · t+${state.elapsedSeconds}s`) : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "fancurves" && <FanCurvePage />}
      {page === "supply" && <SupplyPage />}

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
              // TowerView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the airflow page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <TowerView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  flow={state ? state.intakeCfm / FULL_SPEED_CFM : 0}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Airflow trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · {state.intakeCfm} CFM
                      in, {state.exhaustCfm} out · exhaust fans {state.exhaustFans}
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

      {page === "airflow" && (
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
              {!clogging && anatomy && layoutRows.length > 0 && (
                <div className="btnrow layout-chips" role="group" aria-label="Fan layout">
                  <span className="mini">At full speed:</span>
                  {layoutRows.map((r) => (
                    <button
                      key={r.id}
                      className={picked === r.id ? "primary" : ""}
                      aria-pressed={picked === r.id}
                      title={r.name}
                      onClick={() => {
                        stop();
                        setPicked(picked === r.id ? null : r.id);
                      }}
                    >
                      {LAYOUT_CHIP[r.id] ?? r.name}
                    </button>
                  ))}
                </div>
              )}
              {pickedRow && (
                <div className="mini layout-note">
                  What-if at full speed: {pickedRow.name}. Flows are
                  illustrative, so the widths show proportions. The trace
                  below still plays the layout Dell ships; press the chip
                  again, Step or Run to return to it.
                </div>
              )}
              {anatomy && (
                <TowerView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  banks={air?.banks}
                  exits={air ?? undefined}
                  pressurePa={air?.pa}
                  unfilteredCfm={air?.unfiltered}
                  layout={air?.layout}
                  clogged={pickedRow ? undefined : state?.filterLostPercent}
                  overlay={
                    pickedRow ? undefined : (
                      <FlowLayer
                        paths={anatomy.flowPaths}
                        state={state}
                        trace={trace}
                        offset={2.5}
                      />
                    )
                  }
                />
              )}
              {anatomy && !pickedRow && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {clogging && <SymptomTable rows={symptoms} />}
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
                Highlighted blocks are the parts working at this step. The
                moving markers at the three fan banks are air blown in; the
                markers at the rear vents are air leaving with no fan behind
                them, and each line speeds up with its own airflow in the
                trace. The solid arrows are as wide as their air; the
                column at the lower right is the case pressure, riding the
                square law, and the ticks along the edges mark where a
                case above room pressure leaks outward, not measured
                leaks. Watch the exhaust-fan count: it reads
                zero on every step, including the one where the graphics
                card is at its limit. Click a block to pin what it is; the
                full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ScenarioPicker scenarios={scenarios} scenario={scenario} onPick={pickScenario} />
            <AirflowControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              scenario={clogging}
            />
            <AirflowCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              scenario={clogging}
            />
            {!clogging && <LayoutTable rows={layoutRows} />}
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
