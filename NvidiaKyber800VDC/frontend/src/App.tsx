import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchPowerPath, fetchTour, fetchCounterfactual } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PathView } from "./components/PathView";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import type { Counterfactual } from "./types";
import { FlowLayer, FlowLegend } from "@twinsim/twin-ui";
import { PathControls } from "./components/PathControls";
import { PathCounters } from "./components/PathCounters";
import { LedgerTable } from "./components/LedgerTable";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  LedgerRow,
  PathAnatomy,
  PowerPathState,
  } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  compare: "compare",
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
      : !/^#(anatomy|components|usecases|tour|compare)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<PathAnatomy | null>(null);
  const [trace, setTrace] = useState<PowerPathState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [ledgers, setLedgers] = useState<{
    ledger: LedgerRow[];
    cfLedger: LedgerRow[];
    arithmetic: Arithmetic | null;
  }>({ ledger: [], cfLedger: [], arithmetic: null });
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
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<PowerPathState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchPowerPath()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setLedgers({
          ledger: po.ledger,
          cfLedger: po.cfLedger,
          arithmetic: po.arithmetic,
        });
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
  // The counterfactual's map is fetched the first time the side-by-side
  // view opens (and again on a level change). It carries no trace: both
  // panes read the one cursor below.
  const [cf, setCf] = useState<Counterfactual | null>(null);
  const cfWanted = page === "compare" || cf !== null;
  useEffect(() => {
    if (!cfWanted) return;
    fetchCounterfactual()
      .then(setCf)
      .catch((e) => setError(String(e)));
  }, [level, cfWanted]);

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
      // Linger on long stages (the insulation check and precharge) so
      // their real-world cost is visible.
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
        <h1>NVIDIA 800 VDC · Kyber</h1>
        <nav className="nav">
          <button
            className={page === "poweron" || page === "compare" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Power path
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Grid to GPU map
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
        {(page === "poweron" || page === "compare") && (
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
              // PathView draws 105 x 69: the map plus margins and labels.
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
                <PathView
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
                      Power-path trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · busbar{" "}
                      {Math.round(state.busbarAmps).toLocaleString("en-US")} A
                      at 800 V, {" "}
                      {Math.round(state.cfBusbarAmps).toLocaleString("en-US")}{" "}
                      A at 54 V · AC-to-DC conversions in the rack{" "}
                      {state.inRackAcDcConversions} (54 V design:{" "}
                      {state.cfInRackAcDcConversions})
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

      {(page === "poweron" || page === "compare") && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="poweron-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "poweron" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && page === "compare" && cf && (
                <CompareView
                  stepIndex={cursor}
                  stepCount={trace.length}
                  stepLabel={state?.label}
                  note={cf.note}
                  selected={regionId}
                  left={{
                    title: cf.baseTitle,
                    regions: anatomy.regions,
                    map: (
                      <PathView
                        anatomy={anatomy}
                        active={new Set(state?.activeRegions ?? [])}
                        selected={regionId}
                        onSelect={setRegionId}
                        overlay={
                          <DiffOutline
                            regions={anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                  right={{
                    title: cf.title,
                    regions: cf.anatomy.regions,
                    map: (
                      <PathView
                        anatomy={cf.anatomy}
                        active={counterfactualActive(state?.activeRegions ?? [], cf.litWith)}
                        selected={regionId}
                        onSelect={setRegionId}
                        captions={cf.captions}
                        overlay={
                          <DiffOutline
                            regions={cf.anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                />
              )}
              {anatomy && page !== "compare" && (
                <PathView
                  anatomy={anatomy}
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
              {anatomy && page !== "compare" && (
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
              <div className="mini an-hint">
                Highlighted blocks are energised at this step. The dashed
                blocks are the 54 V design's parts, drawn where they would
                have been; they never light. Watch the comparison table: the
                same busbar power is 800/54 times the current at 54 V, and
                the count of AC-to-DC conversions inside the rack is zero on
                every step. Click a block to pin what it is; the full map
                lives under Grid to GPU map. This architecture is announced,
                not in volume service.
              </div>
            </div>
            <LedgerTable
              ledger={ledgers.ledger}
              cfLedger={ledgers.cfLedger}
              arithmetic={ledgers.arithmetic}
              active={new Set(state?.activeRegions ?? [])}
            />
          </div>

          <aside className="controls">
            <PathControls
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
            <PathCounters
              viz={viz}
              trace={trace}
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
