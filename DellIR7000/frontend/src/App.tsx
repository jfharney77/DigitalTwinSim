import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchScenarios, fetchThermal, fetchTour } from "./api";
import { PlateBar, ScenarioPicker } from "./components/LeakPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { HeatLedgerNote } from "./components/HeatLedger";
import { LoadStepPage } from "./components/LoadStepPage";
import { RackView } from "./components/RackView";
import { FlowLayer, FlowLegend } from "@twinsim/twin-ui";
import { ThermalControls } from "./components/ThermalControls";
import { ThermalCounters } from "./components/ThermalCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { AskPanel } from "@twinsim/twin-ui";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type { LeakOrder, PageCopy, RackAnatomy, Scenario, ThermalState } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "thermal" | "loadstep" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#loadstep")) return "loadstep";
  return "thermal";
}

const PAGE_HASH: Record<Page, string> = {
  thermal: "",
  loadstep: "loadstep",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read at load and on
// every later hashchange.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> start playback at a chosen step; #scenario=<id> and
// &order=<id> pick the trace. They compose with "&" and fall through
// pageFromHash() to the default page.
function hashPart(key: "scenario" | "order" | "step" | "phase"): string | null {
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const [k, v] = part.split("=");
    if (k === key && /^[a-z0-9_-]+$/i.test(v ?? "")) return v;
  }
  return null;
}

const scenarioFromHash = () => hashPart("scenario") ?? "healthy";
const orderFromHash = (): LeakOrder =>
  hashPart("order") === "valve-first" ? "valve-first" : "power-first";

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const step = hashPart("step");
  if (step !== null && /^\d+$/.test(step))
    return Math.min(Number(step), states.length - 1);
  const phase = hashPart("phase");
  if (phase !== null) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // The thermal page owns the bare hash and #step=/#phase= deep links;
    // leaving another page for it must clear that page's hash (including
    // #anatomy/<region>), or a reload would land back on the other page.
    const onOtherPage =
      page === "thermal"
        ? pageFromHash() !== "thermal"
        : !window.location.hash.startsWith(`#${PAGE_HASH[page]}`);
    if (onOtherPage) {
      window.location.hash = PAGE_HASH[page];
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<RackAnatomy | null>(null);
  const [trace, setTrace] = useState<ThermalState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  // The page's own prose rides on the thermal response so it follows the level.
  const [pageCopy, setPageCopy] = useState<PageCopy | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [tourKey, setTourKey] = useState(0);
  const level = useLevel();
  // Which trace is playing. The hash is the source of truth.
  const [scenario, setScenario] = useState(scenarioFromHash);
  const [order, setOrder] = useState<LeakOrder>(orderFromHash);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;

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
    Promise.all([fetchAnatomy(), fetchThermal(scenario, order), fetchScenarios()])
      .then(([an, th, sc]) => {
        setScenarios(sc);
        setAnatomy(an);
        setTrace(th.trace);
        setViz(th.viz ?? null);
        setPageCopy(th.pageCopy ?? null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(th.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        // A scenario id the backend does not know (a mistyped deep link).
        if (scenario !== "healthy" && String(e).includes("404")) {
          setNotice(
            `There is no scenario called "${scenario}". Showing the healthy bring-up.`,
          );
          setScenario("healthy");
          return;
        }
        setError(String(e));
      });
  }, [level, scenario, order]);

  // Follow later hash changes too (back/forward, a pasted deep link, a
  // link from another page) — not just the hash present on first load.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      // A #tour/<id> link followed while the tour is already open (back,
      // forward, a pasted link) must move the player too, not just the URL.
      // The player reads its start step once, so remount it on that step.
      const beat = tourStepFromHash();
      if (beat && beat !== tourStart.current) {
        tourStart.current = beat;
        setTourKey((k) => k + 1);
      }
      const wantedScenario = scenarioFromHash();
      const wantedOrder = orderFromHash();
      if (
        wantedScenario !== scenario ||
        (wantedScenario !== "healthy" && wantedOrder !== order)
      ) {
        // A new trace: start from the top (or the step the hash names) once
        // it has been fetched.
        stop();
        setNotice(null);
        setCursor(0);
        hashApplied.current = false;
        setScenario(wantedScenario);
        setOrder(wantedOrder);
        return;
      }
      const s = initialStepFromHash(trace);
      if (s !== null) {
        stop();
        setCursor(s);
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [trace, stop, scenario, order]);

  const pickScenario = useCallback((id: string, o: LeakOrder) => {
    window.location.hash =
      id === "healthy"
        ? ""
        : `scenario=${id}${o === "valve-first" ? "&order=valve-first" : ""}`;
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
      // Linger on long stages (the leak/flow verification) so their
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

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const leaking = scenario !== "healthy";
  const leak = state?.leakBay
    ? { bay: state.leakBay, isolated: !!state.isolatedBays?.length }
    : null;
  // A closed branch carries nothing, so its flow path is not drawn.
  const flowPaths = anatomy?.flowPaths?.filter(
    (p) => !state?.isolatedBays?.some((b) => p.id === `branch-${b}`),
  );

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>IR7000 + PowerCool</h1>
        <nav className="nav">
          <button
            className={page === "thermal" ? "active" : ""}
            onClick={() => setPage("thermal")}
          >
            Thermal bring-up
          </button>
          <button
            className={page === "loadstep" ? "active" : ""}
            onClick={() => setPage("loadstep")}
          >
            Load step
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the loop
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
        {page === "thermal" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "loadstep" && <LoadStepPage />}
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
              key={tourKey}
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              // RackView draws the map plus a margin and a label strip.
              stageAspect={(tour.mapWidth + 5) / (tour.mapHeight + 9)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the thermal page plays.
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
                      Thermal trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s · IT load{" "}
                      {state.itLoadWatts / 1000} kW = liquid{" "}
                      {state.liquidWatts / 1000} kW + air{" "}
                      {state.airWatts / 1000} kW (illustrative)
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

      {page === "thermal" && (
        <>
          <div className="an-hero">
            <h2>
              {leaking
                ? "What to switch off first when a branch leaks"
                : "What happens when a liquid-cooled rack comes to life"}
            </h2>
            <p>
              {pageCopy?.intro ??
                "A liquid-cooled rack is commissioned before it carries load: fill, pump, verify, then heat. From then on heat in equals heat out, on every step, exactly."}
            </p>
            <button
              className="primary thermal-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {notice && <div className="mini an-error">{notice}</div>}
              {anatomy && (
                <RackView
                  leak={leak}
                  // The leak trace has a third term, heat held in the plates,
                  // which these two ribbons cannot close; it has its own panel.
                  ledger={leaking ? null : state}
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  overlay={
                    <FlowLayer
                      paths={flowPaths}
                      state={state}
                      trace={trace}
                      offset={2.5}
                    />
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={flowPaths} state={state} trace={trace} />
              )}
              {state && !leaking && <HeatLedgerNote />}
              {state && <PlateBar state={state} />}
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
                {pageCopy?.hint ??
                  "Highlighted blocks are the parts doing work at this step. Click a block to pin what it is."}
              </div>
            </div>
          </div>

          <aside className="controls">
            <ScenarioPicker
              scenarios={scenarios}
              scenario={scenario}
              order={order}
              onPick={pickScenario}
            />
            <ThermalControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              note={pageCopy?.playbackNote}
            />
            <ThermalCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              note={pageCopy?.balanceNote}
            />
            {/* Renders nothing unless the backend has an API key (spec 31). */}
            {/* The ask panel answers about the healthy trace only. */}
            {state && !leaking && (
              <AskPanel
                step={state.step}
                stepLabel={state.label}
                level={level}
                onGoToStep={(id) => {
                  const i = trace.findIndex((s) => s.step === id);
                  if (i >= 0) {
                    stop();
                    setCursor(i);
                  }
                }}
              />
            )}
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
