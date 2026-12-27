import { useCallback, useEffect, useRef, useState } from "react";
import { SCHOOL_DAY, fetchAnatomy, fetchDay, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { CartPage } from "./components/CartPage";
import { BoardView, type CartMarks } from "./components/BoardView";
import { DayControls } from "./components/DayControls";
import { ClassroomCounters, ScenarioPicker } from "./components/ClassroomPanels";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ClassroomState, DaySummary, LaptopAnatomy, Scenario } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "cart" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#cart")) return "cart";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  cart: "cart",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #scenario=<id> picks the trace; #step=N / #phase=<name> start playback at a
// chosen step. They combine (#scenario=<id>&phase=charge) and all fall
// through pageFromHash() to the default page.
function hashPart(key: "scenario" | "step" | "phase"): string | null {
  const m = window.location.hash.match(new RegExp(`[#&]${key}=([a-z0-9_-]+)`, "i"));
  return m ? m[1] : null;
}
const scenarioFromHash = () => hashPart("scenario") ?? SCHOOL_DAY;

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

function cartMarks(state: ClassroomState | null, units: number): CartMarks | undefined {
  if (!state) return undefined;
  return {
    plugged: state.plugged,
    unitsCharging: state.unitsCharging,
    unitsFull: state.unitsFull,
    units,
    peakW: state.cartPeakW,
    limitW: state.cartLimitW,
    overLimit: state.overLimit,
  };
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases, /#cart.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|cart|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<LaptopAnatomy | null>(null);
  const [scenario, setScenario] = useState(scenarioFromHash);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  // The tour was written about the ordinary school day and always plays on it.
  const shown = page === "tour" ? SCHOOL_DAY : scenario;
  const [trace, setTrace] = useState<ClassroomState[]>([]);
  const [summary, setSummary] = useState<DaySummary | null>(null);
  const [units, setUnits] = useState(30);
  const [estimateNote, setEstimateNote] = useState("");
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [viz, setViz] = useState<Viz | null>(null);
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
  // Which scenario's trace is loaded: the deep-link is applied again when
  // another scenario's trace arrives.
  const loaded = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<ClassroomState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchDay(shown), fetchScenarios()])
      .then(([an, po, list]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setSummary(po.summary);
        setUnits(po.cart.units);
        setEstimateNote(po.estimateNote);
        setIntro({ title: po.introTitle, body: po.intro });
        setScenarios(list);
        if (loaded.current !== shown) {
          stop();
          // On first load, and in the tour (which drives the cursor itself),
          // only an explicit deep link moves it.
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else if (loaded.current !== null && !window.location.hash.startsWith("#tour")) setCursor(0);
          loaded.current = shown;
        }
      })
      .catch((e) => {
        if (stale) return;
        // A scenario id the backend does not know (a mistyped deep link).
        if (shown !== SCHOOL_DAY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${shown}". Showing the ordinary school day.`);
          setScenario(SCHOOL_DAY);
        } else setError(String(e));
      });
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, shown]);

  const pickScenario = (id: string) => {
    setNotice(null);
    setScenario(id);
    window.location.hash = id === SCHOOL_DAY ? "" : `scenario=${id}`;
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
      // Linger on the longer stretches so their draw is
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
      setPage(pageFromHash());
      const wanted = scenarioFromHash();
      setScenario(wanted);
      // Another scenario: the fetch applies the step once its trace is here.
      if (wanted !== loaded.current) return;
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
        <h1>Dell Chromebook 14</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            A school day
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the laptop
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
            className={page === "cart" ? "active" : ""}
            onClick={() => setPage("cart")}
          >
            The cart
          </button>
          <button
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {page === "day" && (
          <span className="sub">
            {state ? `${state.label} · pack ${state.packPct.toFixed(0)}%` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "cart" && <CartPage />}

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
              // BoardView draws 105 x 73: the map plus margins and label.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the day page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <BoardView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  cart={cartMarks(state, units)}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Day trace: <strong>{state.label}</strong> · pack{" "}
                      {state.packWh.toFixed(1)} Wh, {state.packPct.toFixed(1)}% · cart{" "}
                      {Math.round(state.cartPeakW).toLocaleString("en-US")} W of{" "}
                      {Math.round(state.cartLimitW).toLocaleString("en-US")} W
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

      {page === "day" && (
        <>
          <div className="an-hero">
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
                <BoardView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  cart={cartMarks(state, units)}
                />
              )}
              {notice && <div className="mini an-hint">{notice}</div>}
              {state && (
                <div className="day-desc">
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
              <div className="mini an-hint estimate-note">{estimateNote}</div>
            </div>
          </div>

          <aside className="controls">
            <ScenarioPicker scenarios={scenarios} scenario={scenario} onPick={pickScenario} />
            <DayControls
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
            <ClassroomCounters
              state={state}
              summary={summary}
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
                <div className="mini" style={{ marginTop: 8 }}>
                  Small blocks in the banks are the cart's 30 slots: dotted when the laptop
                  is in class, grey when it waits, yellow while it charges, green when full.
                  The line under the laptop says the same in words.
                </div>
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
