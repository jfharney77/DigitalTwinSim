import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchDock, fetchTour, fetchTourStage } from "./api";
import { AnatomyPage, kindLabel } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DockView } from "./components/DockView";
import { PlugControls } from "./components/PlugControls";
import { PlugCounters } from "./components/PlugCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { setDockModel, useDockModel } from "./dock";
import { DockPicker } from "./components/DockPicker";
import { LaneTable } from "./components/LaneTable";
import { BudgetKey } from "./components/CableBudgets";
import { DriveBars } from "./components/DriveBars";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { DockState, DockAnatomy, DockResponse, HostContract } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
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
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/^#(?:wd25\/)?step=(\d+)$/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/^#(?:wd25\/)?phase=([a-z0-9_-]+)$/i);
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
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<DockAnatomy | null>(null);
  const [trace, setTrace] = useState<DockState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [rating, setRating] = useState(330);
  const [contracts, setContracts] = useState<HostContract[]>([]);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();
  const model = useDockModel();
  const [lanes, setLanes] = useState<DockResponse | null>(null);
  // The guided tour is the Thunderbolt dock's: its map and trace are fetched
  // separately so the picker cannot put the WD25 under its narration.
  const [tourStage, setTourStage] = useState<[DockAnatomy, DockResponse] | null>(null);
  useEffect(() => {
    if (page !== "tour") return;
    fetchTourStage()
      .then(setTourStage)
      .catch((e) => setTourError(String(e)));
  }, [level, page]);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<DockState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchDock()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setRating(po.adapterRatingWatts);
        setContracts(po.contracts);
        setLanes(po.modes ? po : null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, model]);

  // A different dock starts from its own first step (deep links aside).
  const shownModel = useRef(model);
  useEffect(() => {
    if (shownModel.current === model) return;
    shownModel.current = model;
    stop();
    setCursor(0);
    setRegionId(null);
  }, [model, stop]);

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
  const [tourCursor, setTourCursor] = useState(0);
  const tourState = tourStage?.[1].trace[tourCursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the stage a person actually waits for (the displays
      // lighting).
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
      if (window.location.hash.startsWith("#wd25")) setDockModel("wd25");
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
        <h1>{model === "wd25" && page !== "tour" && page !== "usecases" ? "Dell Pro Dock WD25" : "Dell Thunderbolt 5 Smart Dock"}</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One plug-in
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the dock
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Ports &amp; features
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
        {page === "day" && (
          <span className="sub">
            {state ? `${state.label} · contract ${state.contractWatts} W` : "—"}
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
          {tour && tourStage && (
            <TourPlayer
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              // DockView draws 105 x 63: the map plus margins and labels.
              stageAspect={105 / 63}
              regions={tourStage[0].regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the plug-in page plays.
                stop();
                setTourCursor(i);
              }}
              renderStage={(stage) => (
                <DockView
                  anatomy={tourStage[0]}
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
                  {tourState && (
                    <p className="tour-trace">
                      Plug-in trace: <strong>{tourState.label}</strong> · cables to
                      host {tourState.cablesToHost} · contract {tourState.contractWatts} W ·
                      laptop drawing {tourState.hostWatts} W · adapter{" "}
                      {tourState.adapterWatts} W · link {tourState.linkDownGbps} /{" "}
                      {tourState.linkUpGbps} Gb/s (draws and rates illustrative)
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
            <DockPicker />
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            {model === "sd25tb5" && (
              <button
                className="primary day-tour-link"
                onClick={() => setPage("tour")}
              >
                Guided tour
              </button>
            )}
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <DockView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  budgets={model === "sd25tb5" ? state : null}
                />
              )}
              {model === "sd25tb5" && state && <BudgetKey state={state} />}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {model === "sd25tb5" && state && <DriveBars state={state} />}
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
              {model === "wd25" && state?.refused && (
                <div className="day-desc">
                  <strong>Refused:</strong> {state.refused}.
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step, and
                a connector is drawn solid once both of its ends are. The one
                shape between the laptop and the dock is the host cable:
                watch the power path light from the adapter across the dock
                to it, and then the data path fan out from the block behind
                it. Cables to host reads one from the attach to the end.
                Click a block to pin what it is.
              </div>
            </div>
            {model === "wd25" && lanes?.modes && (
              <LaneTable
                rows={lanes.modes}
                budget={lanes.streamBudgetGbps ?? 0}
                dscRatio={lanes.dscRatio ?? 3}
                notes={lanes.notes ?? []}
              />
            )}
          </div>

          <aside className="controls">
            <PlugControls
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
            <PlugCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              adapterRatingWatts={rating}
              contracts={contracts}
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
                  kindLabel={(k) => kindLabel(k, model)}
                />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
