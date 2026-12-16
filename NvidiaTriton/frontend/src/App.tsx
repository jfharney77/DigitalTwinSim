import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchCounterfactual,
  fetchBatch,
  fetchScenarios,
  fetchTour,
  runBatch,
} from "./api";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { FrontierPage } from "./components/FrontierPage";
import { GeneratePage } from "./components/GeneratePage";
import { PipelineView } from "./components/PipelineView";
import { BatchControls } from "./components/BatchControls";
import { BatchCounters } from "./components/BatchCounters";
import { ShapesPanel } from "./components/ShapesPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Counterfactual,
  Explain,
  RunResponse,
  RunSummary,
  Scenario,
  ScenarioInfo,
} from "./types";
import { CompareView, DiffOutline, diffRegions } from "@twinsim/twin-ui";
import type {
  BatchState,
  BatchRecord,
  ComparisonRow,
  ModelSettings,
  PipelineAnatomy,
  } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page =
  | "batch"
  | "anatomy"
  | "components"
  | "usecases"
  | "tour"
  | "compare"
  | "frontier"
  | "generate";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  if (h.startsWith("#frontier")) return "frontier";
  if (h.startsWith("#generate")) return "generate";
  return "batch";
}

const PAGE_HASH: Record<Page, string> = {
  batch: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  compare: "compare",
  frontier: "frontier",
  generate: "generate",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
// All of them fall through pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [DEFAULT_SCENARIO, "queue-overflows"];

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// The starting cursor a #step=/#phase= link names, or null when the hash
// names neither (or an unknown phase) and playback starts at 0.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase !== undefined) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

// The side-by-side view lights each pane's own lane only: what the trace
// lights, less the parts that map draws dashed (the other configuration).
function ownLane(
  anatomy: PipelineAnatomy,
  active: string[],
  ghostKind: string,
): Set<string> {
  const dashed = new Set(
    anatomy.regions.filter((r) => r.kind === ghostKind).map((r) => r.id),
  );
  return new Set(active.filter((id) => !dashed.has(id)));
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenarioInfo, setScenarioInfo] = useState<ScenarioInfo | null>(null);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in
    // the address bar.
    const want =
      page === "batch" && scenario !== DEFAULT_SCENARIO
        ? `scenario=${scenario}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|compare|frontier|generate)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  const [anatomy, setAnatomy] = useState<PipelineAnatomy | null>(null);
  const [trace, setTrace] = useState<BatchState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [settings, setSettings] = useState<ModelSettings | null>(null);
  const [comparison, setComparison] = useState<ComparisonRow[]>([]);
  const [runs, setRuns] = useState<{ batches: BatchRecord[]; singleBatches: BatchRecord[] } | null>(null);
  const [configText, setConfigText] = useState("");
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  // A new scenario is a new trace, which starts from the hash's step
  // or from zero.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  // While a lab is open the trace below is the reader's own scenario, run by
  // the backend's scheduler (POST /api/batch), not the fixed one.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labScenario, setLabScenario] = useState<Scenario | null>(null);
  const [runSummary, setRunSummary] = useState<RunSummary | null>(null);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const labRun = labsOpen && page !== "tour" ? labScenario : null;
  const labKey = labRun ? JSON.stringify(labRun) : "";
  const playedLabKey = useRef("");
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<BatchState[]>([]);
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
    Promise.all([
      fetchAnatomy(),
      labRun ? runBatch(labRun) : fetchBatch(liveScenario),
    ])
      .then(([an, po]) => {
        if (stale) return;
        setRunSummary("summary" in po ? (po as RunResponse).summary : null);
        setScenarioInfo(po.scenario ?? null);
        traceRef.current = po.trace;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setSettings(po.settings);
        setComparison(po.comparison);
        setRuns({ batches: po.batches, singleBatches: po.singleBatches });
        setConfigText(po.configText);
        setIntro({ title: po.introTitle, body: po.intro });
        if (labKey) {
          // A new lab scenario is a new trace: show its closing totals. A
          // reading-level refetch of the same scenario leaves the cursor.
          if (playedLabKey.current !== labKey) {
            stop();
            setCursor(po.trace.length - 1);
          }
          playedLabKey.current = labKey;
          appliedFor.current = null;
          loadedOnce.current = true;
          return;
        }
        if (playedLabKey.current) {
          // Back from a lab to the fixed trace: start it from the top.
          playedLabKey.current = "";
          appliedFor.current = null;
        }
        if (appliedFor.current !== liveScenario) {
          const s = initialStepFromHash(po.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(s ?? 0);
          } else if (s !== null) {
            setCursor(s);
          }
          appliedFor.current = liveScenario;
          loadedOnce.current = true;
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario, stop, labKey]);

  useEffect(() => {
    fetchLabs()
      .then(setLabs)
      .catch(() => setLabs([])); // no labs; the trace still plays
    fetchExplain()
      .then(setExplains)
      .catch(() => setExplains([]));
  }, [level]);

  // Labs: a lab's start scenario becomes the scenario the inputs edit.
  const loadLabStart = useCallback((lab: Lab) => {
    setLabScenario(lab.start);
  }, []);
  const selectLab = useCallback((lab: Lab) => {
    window.location.hash = `lab=${lab.id}`;
  }, []);
  // Apply a #lab=<id> deep link once the labs arrive.
  const labHashApplied = useRef(false);
  useEffect(() => {
    if (labHashApplied.current || labs.length === 0) return;
    labHashApplied.current = true;
    const lab = labs.find((l) => l.id === labFromHash().id);
    if (lab) loadLabStart(lab);
  }, [labs, loadLabStart]);
  const labsRef = useRef<Lab[]>([]);
  labsRef.current = labs;

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the default trace still plays
  }, [level]);

  // The picker: a new scenario is a new trace, so playback stops and the
  // cursor returns to the first step (the fetch effect above does both).
  const chooseScenario = useCallback((id: string) => {
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO
        ? window.location.pathname + window.location.search
        : `#scenario=${id}`,
    );
    appliedFor.current = null;
    setScenario(id);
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

  // The other configuration's map is fetched the first time the
  // side-by-side view opens, and again when the reading level changes.
  const [cf, setCf] = useState<Counterfactual | null>(null);
  const cfWanted = page === "compare" || cf !== null;
  useEffect(() => {
    if (!cfWanted) return;
    fetchCounterfactual()
      .then(setCf)
      .catch((e) => setError(String(e)));
  }, [level, cfWanted]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the long stage (a lone request held for the delay) so
      // its real cost is visible.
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
      const next = pageFromHash();
      setPage(next);
      // #labs and #lab=<id> open the labs on the trace page; any other
      // hash closes them and the fixed trace plays again.
      const lh = labFromHash();
      setLabsOpen(lh.open);
      if (lh.open) {
        setActiveLabId(lh.id);
        const lab = labsRef.current.find((l) => l.id === lh.id);
        if (lab) loadLabStart(lab);
        else setLabScenario(null);
        return;
      }
      if (next !== "batch") return;
      const nextScenario = scenarioFromHash();
      if (nextScenario !== scenarioRef.current) {
        // A different trace: the fetch effect places the cursor once it
        // has the right steps to place it in.
        appliedFor.current = null;
        setScenario(nextScenario);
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
  }, [stop, loadLabStart]);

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
        <h1>NVIDIA Dynamo-Triton</h1>
        <nav className="nav">
          <button
            className={(page === "batch" && !labsOpen) || page === "compare" ? "active" : ""}
            onClick={() => {
              if (labsOpen) window.location.hash = "";
              setPage("batch");
            }}
          >
            Dynamic batching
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
            className={page === "frontier" ? "active" : ""}
            onClick={() => setPage("frontier")}
          >
            Delay frontier
          </button>
          <button
            className={page === "generate" ? "active" : ""}
            onClick={() => setPage("generate")}
          >
            Generate
          </button>
          <button
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
          <button
            className={labsOpen && page === "batch" ? "active nav-labs" : "nav-labs"}
            onClick={() => {
              const open = labsOpen && page === "batch";
              window.location.hash = open ? "" : activeLabId ? `lab=${activeLabId}` : "labs";
            }}
          >
            Labs
          </button>
        </nav>
        {(page === "batch" || page === "compare") && (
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
      {page === "frontier" && <FrontierPage />}
      {page === "generate" && <GeneratePage />}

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
              // PipelineView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the batching page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PipelineView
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
                      Batching trace: <strong>{state.label}</strong> · batched{" "}
                      {state.served} answered, {state.queued} queued ·
                      unbatched {state.singleServed} answered,{" "}
                      {state.singleQueued} queued · dropped{" "}
                      {state.requestsDropped} · held past the delay{" "}
                      {state.maxQueueDelayExceeded}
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

      {(page === "batch" || page === "compare") && (
        <>
          {labsOpen && page === "batch" && (
            <LabPanel
              labs={labs}
              lab={activeLab}
              scenario={labScenario}
              explains={explains}
              idleNote="A server that is sent nothing, or that rejects its traffic, passes nothing."
              controls={
                labScenario && (
                  <LabControls
                    scenario={labScenario}
                    summary={runSummary}
                    onChange={setLabScenario}
                  />
                )
              }
              onSelect={selectLab}
              onLoadStart={loadLabStart}
              onClose={() => {
                window.location.hash = "";
              }}
            />
          )}
          <div className="an-hero" hidden={labsOpen && page === "batch"}>
            <h2>{scenarioInfo ? scenarioInfo.name : (intro?.title ?? "")}</h2>
            <p>{scenarioInfo ? scenarioInfo.summary : (intro?.body ?? "")}</p>
            {scenarioInfo && (
              <p className="scenario-line">
                <strong>What fails.</strong> {scenarioInfo.whatFails}{" "}
                <strong>What still holds.</strong> {scenarioInfo.whatHolds}
              </p>
            )}
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="poweron-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "batch" : "compare")}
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
                      <PipelineView
                        anatomy={anatomy}
                        active={ownLane(anatomy, state?.activeRegions ?? [], cf.ghostKind)}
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
                      <PipelineView
                        anatomy={cf.anatomy}
                        active={ownLane(cf.anatomy, state?.activeRegions ?? [], cf.ghostKind)}
                        selected={regionId}
                        onSelect={setRegionId}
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
                <PipelineView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  executions={
                    runs && settings && state
                      ? { ...runs, maxBatchSize: settings.maxBatchSize, elapsedUs: state.elapsedUs }
                      : undefined
                  }
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {configText && (
                <details className="sql-block">
                  <summary>The model configuration this trace runs</summary>
                  <pre>{configText}</pre>
                </details>
              )}
              {scenarioInfo && (
                <div className="scenario-basis">
                  <p>
                    <strong>What is documented and what is this twin's reading.</strong>{" "}
                    {scenarioInfo.basis}
                  </p>
                  <div className="an-sources">
                    {scenarioInfo.sources.map((src) => (
                      <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
                        {src.label} ↗
                      </a>
                    ))}
                  </div>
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
                Highlighted blocks are the parts doing work at this step.
                The top lane is the model with dynamic batching; the dashed
                bottom lane is the same model with batching off, sent the
                same requests at the same instants. Watch the batcher: it
                is lit while it is holding a request or sending a batch,
                and the line into the instance goes heavy when a batch is
                on the GPU. A real server runs one configuration or the
                other; they are drawn together so the two ledgers can be
                compared. Click a block to pin what it is; the full map
                lives under Inside the server.
              </div>
              {page === "batch" && !labsOpen && scenario === DEFAULT_SCENARIO && (
                <ShapesPanel />
              )}
            </div>
          </div>

          <aside className="controls">
            <BatchControls
              labRun={labRun !== null}
              scenarios={labRun ? [] : scenarios}
              scenarioId={scenario}
              onScenario={chooseScenario}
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
            <BatchCounters
              viz={viz}
              trace={trace}
              state={state}
              settings={settings}
              comparison={comparison}
              stepIndex={cursor}
              stepCount={trace.length}
              labRun={labRun !== null}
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
