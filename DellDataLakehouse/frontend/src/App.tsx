import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchQuery, fetchTour, fetchCounterfactual, fetchCompaction, fetchExchange } from "./api";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import type { Counterfactual } from "./types";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { QueryPathView } from "./components/QueryPathView";
import { QueryControls } from "./components/QueryControls";
import { CompactionPanel } from "./components/CompactionPanel";
import type { CompactionInputs } from "./components/CompactionPanel";
import { ExchangePanel } from "./components/ExchangePanel";
import type { ExchangeInputs } from "./components/ExchangePanel";
import { QueryCounters } from "./components/QueryCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  LakehouseAnatomy,
  QueryState,
  SourceLedger,
  CompactionResponse,
  ExchangeResponse,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "query" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "query";
}

const PAGE_HASH: Record<Page, string> = {
  query: "",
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
  if (h === "#exchange") {
    const i = states.findIndex((s) => s.phase === "join");
    return i >= 0 ? i : null;
  }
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

  const [anatomy, setAnatomy] = useState<LakehouseAnatomy | null>(null);
  const [trace, setTrace] = useState<QueryState[]>([]);
  const [ledger, setLedger] = useState<SourceLedger[]>([]);
  const [sql, setSql] = useState("");
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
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
  const traceRef = useRef<QueryState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchQuery()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setLedger(po.ledger);
        setSql(po.sql);
        setIntro({ title: po.introTitle, body: po.intro });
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

  // DCI-185: the small-files question, off until asked for (#small-files).
  const [smallFiles, setSmallFiles] = useState(() => window.location.hash === "#small-files");
  const [compaction, setCompaction] = useState<CompactionResponse | null>(null);
  const [inputs, setInputs] = useState<CompactionInputs>({
    filesPerH: 240,
    hotShare: 0.8,
    compactionCostS: 600,
    intervalH: null,
  });
  useEffect(() => {
    if (!smallFiles) return;
    let live = true;
    // Untouched inputs send no parameters, so a static snapshot answers them.
    fetchCompaction({
      ...(inputs.filesPerH !== 240 && { files_per_h: inputs.filesPerH }),
      ...(inputs.hotShare !== 0.8 && { hot_share: inputs.hotShare }),
      ...(inputs.compactionCostS !== 600 && { compaction_cost_s: inputs.compactionCostS }),
      ...(inputs.intervalH !== null && { interval_h: inputs.intervalH }),
    })
      .then((d) => live && setCompaction(d))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [smallFiles, inputs, level]);

  // TI-069: what the joins move between workers, off until asked for (#exchange).
  const [exchangeOpen, setExchangeOpen] = useState(() => window.location.hash === "#exchange");
  const [exchange, setExchange] = useState<ExchangeResponse | null>(null);
  const [plans, setPlans] = useState<ExchangeInputs>({});
  useEffect(() => {
    if (!exchangeOpen) return;
    let live = true;
    // Untouched inputs send no parameters, so a static snapshot answers them.
    fetchExchange(plans)
      .then((d) => live && setExchange(d))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [exchangeOpen, plans, level]);

  const state = trace[cursor] ?? null;
  // What is lit in the other design's pane: what the trace lights, plus each
  // promoted part whose litWith regions are lit, minus the parts that design
  // does not have (they are dashed there and stay dark).
  const cfActive = new Set(
    [...counterfactualActive(state?.activeRegions ?? [], cf?.litWith)].filter(
      (id) => cf?.anatomy.regions.find((r) => r.id === id)?.kind !== "ghost",
    ),
  );
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the no-pushdown scan) so their real cost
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
      setSmallFiles(window.location.hash === "#small-files");
      setExchangeOpen(window.location.hash === "#exchange");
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
        <h1>Dell Data Lakehouse</h1>
        <nav className="nav">
          <button
            className={page === "query" || page === "compare" ? "active" : ""}
            onClick={() => setPage("query")}
          >
            Federated query
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the lakehouse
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
        {(page === "query" || page === "compare") && (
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
              // QueryPathView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the query page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <QueryPathView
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
                      Query trace: <strong>{state.label}</strong> · left at
                      source {state.rowsLeftAtSourceM.toLocaleString("en-US")} M
                      rows · moved{" "}
                      {state.rowsMovedToEngineM.toLocaleString("en-US")} M ·
                      copied to a warehouse first {state.copiedToWarehouseGb} GB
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

      {(page === "query" || page === "compare") && (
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
              onClick={() => setPage(page === "compare" ? "query" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>{" "}
            <button
              className="poweron-tour-link"
              aria-pressed={smallFiles}
              onClick={() => {
                window.location.hash = smallFiles ? "" : "small-files";
                setSmallFiles(!smallFiles);
                setExchangeOpen(false);
              }}
            >
              {smallFiles ? "Hide small files" : "Small files in the lake table"}
            </button>{" "}
            <button
              className="poweron-tour-link"
              aria-pressed={exchangeOpen}
              onClick={() => {
                window.location.hash = exchangeOpen ? "" : "exchange";
                setExchangeOpen(!exchangeOpen);
                setSmallFiles(false);
              }}
            >
              {exchangeOpen ? "Hide join traffic" : "What the join moves"}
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
                        <QueryPathView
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
                        <QueryPathView
                          anatomy={cf.anatomy}
                          active={cfActive}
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
                <QueryPathView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {exchangeOpen && exchange && (
                <ExchangePanel data={exchange} inputs={plans} onInputs={setPlans} />
              )}
              {smallFiles && compaction && (
                <CompactionPanel data={compaction} inputs={inputs} onInputs={setInputs} />
              )}
              {sql && (
                <details className="sql-block">
                  <summary>The query this trace follows</summary>
                  <pre>{sql}</pre>
                </details>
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
                Highlighted blocks are the parts doing work at this step.
                Watch the network strip in the middle: it lights only while
                rows are crossing, and the heavy lines show which source the
                workers are reading. The dashed box under the engine is the
                warehouse copy; no step lights it. The three scans are drawn
                one after another so each can be read. Click a block to pin
                what it is; the full map lives under Inside the lakehouse.
              </div>
            </div>
          </div>

          <aside className="controls">
            <QueryControls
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
            <QueryCounters
              state={state}
              ledger={ledger}
              lakeNote={smallFiles ? compaction?.ledgerNote : undefined}
              betweenWorkersGb={
                exchangeOpen && exchange && state
                  ? ["join", "result", "done"].includes(state.phase)
                    ? exchange.movedBetweenWorkersGb
                    : 0
                  : undefined
              }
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
