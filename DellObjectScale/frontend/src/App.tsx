import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchAnatomy, fetchCounterfactual, fetchObject, fetchReadTail, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ObjectPathView } from "./components/ObjectPathView";
import { ObjectControls } from "./components/ObjectControls";
import { ObjectCounters } from "./components/ObjectCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import type { Counterfactual } from "./types";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  KeyRow,
  ObjectAnatomy,
  ObjectState,
  RebalancePlan,
  ReadTailResponse,
  } from "./types";
import { Legend } from "@twinsim/twin-ui";
import { ChunkLegend, ChunkOverlay } from "./components/ChunkOverlay";
import { nodeNotes, pipLayout } from "./chunkPips";
import { RebalancePanel } from "./components/RebalancePanel";
import { ReadTailPanel } from "./components/ReadTailPanel";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "object" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "object";
}

const PAGE_HASH: Record<Page, string> = {
  object: "",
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

// What is lit on the other design's map: the trace's own regions, plus a
// promoted part when the parts it stands in for are lit, minus the parts the
// other design does not have (a dashed block never lights).
function otherActive(active: string[], cf: Counterfactual): Set<string> {
  const lit = counterfactualActive(active, cf.litWith);
  for (const r of cf.anatomy.regions) if (r.kind === "ghost") lit.delete(r.id);
  return lit;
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

  const [anatomy, setAnatomy] = useState<ObjectAnatomy | null>(null);
  const [trace, setTrace] = useState<ObjectState[]>([]);
  const [keys, setKeys] = useState<KeyRow[]>([]);
  const [traceKey, setTraceKey] = useState("");
  const [question, setQuestion] = useState("");
  const [rebalance, setRebalance] = useState<RebalancePlan | null>(null);
  const [readTail, setReadTail] = useState<ReadTailResponse | null>(null);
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<ObjectState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchObject()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setKeys(po.keys);
        setTraceKey(po.key);
        setQuestion(po.question);
        setRebalance(po.rebalance ?? null);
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
  // The read-tail grid (DCI-138) is fetched the first time the get-wide
  // step is shown; it carries no leveled prose.
  const readTailWanted = state?.phase === "get-wide" || readTail !== null;
  useEffect(() => {
    if (!readTailWanted || readTail !== null) return;
    fetchReadTail()
      .then(setReadTail)
      .catch((e) => setError(String(e)));
  }, [readTailWanted, readTail]);
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the listing) so their real cost is visible.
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

  // The chunk drawn on the node columns: which columns are hollow on this
  // step, and what each one holds, for its accessible name.
  const chunkHollow = useMemo(
    () => new Set(anatomy && state ? pipLayout(state, anatomy.regions).hollow : []),
    [anatomy, state],
  );
  const chunkNotes = useMemo(
    () => (anatomy && state ? nodeNotes(state, anatomy.regions) : {}),
    [anatomy, state],
  );

  return (
    <div className="app dell">
      <header>
        <h1>Dell ObjectScale</h1>
        <nav className="nav">
          <button
            className={page === "object" || page === "compare" ? "active" : ""}
            onClick={() => setPage("object")}
          >
            Life of an object
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The object path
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
        {(page === "object" || page === "compare") && (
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
              // ObjectPathView draws 105 x 66: the map plus margins and labels.
              stageAspect={105 / 66}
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
                <ObjectPathView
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
                      Trace: <strong>{state.label}</strong> · objects{" "}
                      {state.objects.toLocaleString("en-US")} · namespace
                      depth {state.namespaceDepth} · directories{" "}
                      {state.directories} · keys changed {state.keysChanged}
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

      {(page === "object" || page === "compare") && (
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
              onClick={() => setPage(page === "compare" ? "object" : "compare")}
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
                      <ObjectPathView
                        anatomy={anatomy}
                        active={new Set(state?.activeRegions ?? [])}
                        selected={regionId}
                        onSelect={setRegionId}
                        hollow={chunkHollow}
                        regionNote={(id) => chunkNotes[id]}
                        overlay={
                          <>
                            <DiffOutline
                              regions={anatomy.regions}
                              ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                              offset={2.5}
                            />
                            <ChunkOverlay regions={anatomy.regions} state={state} />
                          </>
                        }
                      />
                    ),
                  }}
                  right={{
                    title: cf.title,
                    regions: cf.anatomy.regions,
                    map: (
                      <ObjectPathView
                        anatomy={cf.anatomy}
                        active={otherActive(state?.activeRegions ?? [], cf)}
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
                <ObjectPathView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  hollow={chunkHollow}
                  regionNote={(id) => chunkNotes[id]}
                  overlay={<ChunkOverlay regions={anatomy.regions} state={state} />}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {rebalance && state && state.rebalanceHours > 0 && state.phase !== "get-wide" && (
                <RebalancePanel plan={rebalance} />
              )}
              {readTail && state?.phase === "get-wide" && <ReadTailPanel data={readTail} />}
              {question && (
                <details className="sql-block">
                  <summary>The question asked of the bucket</summary>
                  <pre>{question}</pre>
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
                Watch the wide band in the middle: it lights when a key is
                resolved or the bucket is listed, and it stays dark for the
                search. The dashed column on the right is the directory
                tree a file system would have; no step lights it. Sixteen
                node columns are drawn and eight join late in the trace;
                until then they are drawn hollow. The bars and pips on the
                nodes are one chunk: three whole copies while it is open,
                then sixteen fragments, and half of them move when the
                cluster doubles. The copies written for the later object
                belong to another chunk and are not drawn. Which nodes hold
                which pieces is illustrative, and so is the query syntax. Click a block to pin what it is; the
                full map lives under The object path.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ObjectControls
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
            <ObjectCounters
              state={state}
              keys={keys}
              rebalance={rebalance}
              traceKey={traceKey}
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
                <ChunkLegend />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
