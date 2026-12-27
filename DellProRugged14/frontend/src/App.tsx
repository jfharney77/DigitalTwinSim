import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchBuildShift, fetchColdShift, fetchShift, fetchTour } from "./api";
import { DEFAULT_SETUP, hashFor, isDefault, setupFromHash, type Setup } from "./build";
import { SetupControls } from "./components/SetupControls";
import { SetupNotes } from "./components/SetupNotes";
import { crossesInstalledAt, ledgerSegments } from "./powerGlyphs";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PoolPage } from "./components/PoolPage";
import { PowerMapView } from "./components/PowerMapView";
import { ShiftControls } from "./components/ShiftControls";
import { ShiftCounters } from "./components/ShiftCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { BuildShiftResponse, ColdShiftResponse, LaptopAnatomy, ShiftState } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "shift" | "anatomy" | "components" | "usecases" | "pool" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#pool")) return "pool";
  return "shift";
}

const PAGE_HASH: Record<Page, string> = {
  shift: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  pool: "pool",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/^#step=(\d+)$/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/^#phase=([a-z0-9_-]+)$/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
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
      : !/^#(anatomy|components|usecases|tour|pool)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<LaptopAnatomy | null>(null);
  const [trace, setTrace] = useState<ShiftState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [budget, setBudget] = useState({ pack: 53.5, installed: 107 });
  const [cursor, setCursor] = useState(0);
  // Another build or the cold, shown on the shift page only. The tour always
  // plays the default trace.
  const [setup, setSetup] = useState<Setup>(() => setupFromHash(window.location.hash) ?? DEFAULT_SETUP);
  const [build, setBuild] = useState<BuildShiftResponse | null>(null);
  const [cold, setCold] = useState<ColdShiftResponse | null>(null);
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<ShiftState[]>([]);
  traceRef.current = trace;
  const shownRef = useRef<ShiftState[]>([]);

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
    Promise.all([fetchAnatomy(), fetchShift()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setBudget({ pack: po.packWhFull, installed: po.installedWhAtStart });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const wantsOther = !isDefault(setup);
  useEffect(() => {
    let stale = false;
    const fail = (e: unknown) => !stale && setError(String(e));
    if (setup.cold) {
      fetchColdShift(setup.spare, setup.model)
        .then((r) => {
          if (stale) return;
          setCold(r);
          setBuild(null);
        })
        .catch(fail);
    } else if (wantsOther) {
      fetchBuildShift(setup.model, setup.secondBay)
        .then((r) => {
          if (stale) return;
          setBuild(r);
          setCold(null);
        })
        .catch(fail);
    } else {
      setBuild(null);
      setCold(null);
    }
    return () => {
      stale = true;
    };
  }, [level, setup, wantsOther]);

  const other = page === "shift" && wantsOther ? (cold ?? build) : null;
  const shown: ShiftState[] = other?.trace ?? trace;
  const state = shown[cursor] ?? null;
  const done = cursor >= shown.length - 1 && shown.length > 0;
  const installed = other?.installedWhAtStart ?? budget.installed;

  shownRef.current = shown;

  const chooseSetup = (next: Setup) => {
    stop();
    setSetup(next);
    const want = hashFor(next);
    if (want) window.location.hash = want;
    else window.history.replaceState(null, "", window.location.pathname + window.location.search);
  };

  // The watts drawn on the map (DCI-206): all read from the trace.
  const crossing = shown.length ? crossesInstalledAt(shown, installed) : null;
  const strip =
    state && shown.length
      ? {
          shares: ledgerSegments(shown, cursor),
          installedWh: installed,
          note:
            crossing && cursor >= crossing.step
              ? `passed ${installed} Wh ${Math.round(crossing.hours * 60)} min into step ${crossing.step}`
              : "",
        }
      : undefined;
  const coldState = other && cold ? (cold.trace[cursor] ?? null) : null;
  const bayTemp = (t: number | null, w: number | null) => (t === null || w === null ? null : { tempC: t, availW: w });
  const temps = coldState
    ? {
        left: bayTemp(coldState.leftBayTempC, coldState.leftBayAvailW),
        right: bayTemp(coldState.rightBayTempC, coldState.rightBayAvailW),
      }
    : undefined;
  const panelLabel = build && other ? { panel: build.panelLabel } : undefined;

  const run = useCallback(() => {
    const trace = shownRef.current;
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the stretch with a bay open, where one pack carries
      // everything.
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
  }, [stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, shownRef.current.length - 1));
  }, [stop]);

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
      const linked = setupFromHash(window.location.hash);
      if (linked) setSetup(linked);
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

  // What sits in each bay at the cursor: the map draws an open bay open.
  const bays = state
    ? {
        left: { pack: state.leftBayPack, wh: state.leftBayWh },
        right: { pack: state.rightBayPack, wh: state.rightBayWh },
      }
    : undefined;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro Rugged 14</h1>
        <nav className="nav">
          <button
            className={page === "shift" ? "active" : ""}
            onClick={() => setPage("shift")}
          >
            A shift on swapped batteries
          </button>
          <button
            className={page === "pool" ? "active" : ""}
            onClick={() => setPage("pool")}
          >
            Spare pool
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
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {page === "shift" && (
          <span className="sub">
            {state
              ? `${state.label} · ${state.powerInterruptions} power interruptions`
              : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "pool" && <PoolPage />}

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
              // PowerMapView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the shift page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PowerMapView
                  anatomy={anatomy}
                  active={stage.lit}
                  bays={bays}
                  packWhFull={budget.pack}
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
                      Shift trace: <strong>{state.label}</strong> · power
                      interruptions {state.powerInterruptions} · batteries
                      present {state.batteriesPresent} / 2 · swaps completed{" "}
                      {state.swapsCompleted} · {state.systemWatts} W on the
                      bus · {state.deliveredWhTotal.toFixed(1)} Wh delivered
                      (watts illustrative)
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

      {page === "shift" && (
        <>
          <div className="an-hero">
            <h2>{other ? other.introTitle : (intro?.title ?? "")}</h2>
            <p>{other ? other.intro : (intro?.body ?? "")}</p>
            <button
              className="primary shift-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <PowerMapView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  bays={bays}
                  packWhFull={budget.pack}
                  selected={regionId}
                  onSelect={setRegionId}
                  split={state ?? undefined}
                  aloneHours={state && state.supplyingBay !== "none" ? state.supplyingHours : undefined}
                  ledger={strip}
                  temps={temps}
                  bootThresholdC={other && cold ? cold.bootThresholdC : undefined}
                  airbay={other !== null && build?.secondBay === "airbay"}
                  labels={panelLabel}
                />
              )}
              {state && (
                <div className="shift-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {other && <SetupNotes build={build} cold={cold} />}
              <TraceViz
                viz={viz}
                trace={shown}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              <div className="mini an-hint">
                {other ? (
                  <>
                    Highlighted blocks are the parts carrying power at this
                    step, and the highlighted bay is the one feeding the bus.
                    Nothing is highlighted once the machine has lost power.
                    Click a block to pin what it is.
                  </>
                ) : (
                  <>
                Highlighted blocks are the parts carrying power at this
                step, and the highlighted bay is the one feeding the bus. A
                bay drawn dashed is open: its pack has been pulled. Watch
                power interruptions stay at zero while batteries present
                goes from two to one and back. Every load hangs off the bus,
                never off a bay, which is why an open bay changes nothing
                above the bus. Click a block to pin what it is.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <ShiftControls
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
            <SetupControls setup={setup} onChange={chooseSetup} />
            <ShiftCounters
              state={state}
              stepIndex={cursor}
              stepCount={shown.length}
              packWhFull={budget.pack}
              installedWhAtStart={installed}
              phaseText={other ? (state?.powerInterruptions && state.supplyingBay === "none" ? "no power" : state?.label) : undefined}
              note={
                other
                  ? cold
                    ? "Each pack holds 53.5 Wh (Dell). The pack's cold behaviour, the loads and the durations are estimates."
                    : "Power interruptions counts each time no seated pack could cover the load. The pack size is Dell's; durations, computing and radio watts are the twin's illustrative figures."
                  : undefined
              }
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
