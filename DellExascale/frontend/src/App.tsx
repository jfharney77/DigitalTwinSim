import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchDataPath, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PlatformView } from "./components/PlatformView";
import { DataControls } from "./components/DataControls";
import { DataCounters } from "./components/DataCounters";
import SmallFilesPanel from "./components/SmallFilesPanel";
import { StripeLayer } from "./components/StripeLayer";
import { SumBar } from "./components/SumBar";
import { flowDirection, flowHopsFor, pipes } from "./stripeGlyphs";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import { FlowLayer, FlowLegend } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type { DataState, PlatformAnatomy, } from "./types";
import { Legend } from "@twinsim/twin-ui";

// PlatformView draws the 100 x 72 map inside a 2.5-unit outline margin plus
// 4 units of orientation labels: 105 x 81.
const TOUR_STAGE_ASPECT = 105 / 81;

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "datapath" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "datapath";
}

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// Deep-link into the trace: #step=N (clamped) or #phase=<name> (first
// matching state). Returns null when the hash names neither.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/#step=(\d+)$/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/#phase=([a-z0-9_-]+)$/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
    return i >= 0 ? i : null;
  }
  return null;
}

const PAGE_HASH: Record<Page, string> = {
  datapath: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Rewrite the hash only when it names a different page, so a
    // #step=/#phase= deep link on the data path survives. (Comparing with
    // startsWith against the data path's empty hash matched everything, so
    // switching back to Data path never left #components in the URL.)
    if (pageFromHash() !== page) {
      window.location.hash = PAGE_HASH[page];
    }
    document.body.classList.add("dell-body");
  }, [page]);
  // Back/forward and hand-edited hashes switch pages too.
  useEffect(() => {
    const onHash = () => setPage(pageFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const [anatomy, setAnatomy] = useState<PlatformAnatomy | null>(null);
  const [trace, setTrace] = useState<DataState[]>([]);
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
  // Apply a #step=/#phase= deep link only on the first successful load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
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
    Promise.all([fetchAnatomy(), fetchDataPath()])
      .then(([an, dp]) => {
        setAnatomy(an);
        setTrace(dp.trace);
        setViz(dp.viz ?? null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(dp.trace);
          if (start !== null) setCursor(start);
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

  // A #step=/#phase= typed into an already-open page moves the cursor too.
  useEffect(() => {
    const onHash = () => {
      const start = initialStepFromHash(trace);
      if (start !== null) {
        stop();
        setCursor(start);
      }
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [trace, stop]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the stages with more dwell ticks (the checkpoint burst
      // most). Screen time only; elapsedSeconds carries the seconds.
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

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;
  // The flow markers run the way the pipes point: backwards on the
  // checkpoint's write, and down to the object engine while data tiers.
  const flowPaths = flowHopsFor(
    state ? flowDirection(state.phase) : null,
    anatomy?.flowPaths,
    anatomy ? pipes(state, anatomy) : [],
  );

  return (
    <div className="app dell">
      <header>
        <h1>Exascale + Lightning</h1>
        <nav className="nav">
          <button
            className={page === "datapath" ? "active" : ""}
            onClick={() => setPage("datapath")}
          >
            Data path
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the rack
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
        {page === "datapath" && (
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
              stageAspect={TOUR_STAGE_ASPECT}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the data-path page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PlatformView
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
                      Data-path trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative)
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

      {page === "datapath" && (
        <>
          <div className="an-hero">
            <h2>How a parallel file system keeps thousands of GPUs fed</h2>
            {level <= 2 ? (
              <p>
                Storage systems like PowerStore and PowerMax, shown
                elsewhere in this collection, send every piece of data
                through one special computer called a controller, so that
                controller's top speed is the whole system's top speed. This
                system works differently. A file here is cut into pieces,
                called stripes, and those pieces are spread across several
                storage servers. A computer that wants the file asks one
                dedicated server a single question — which servers hold the
                pieces of this file? — and after that it reads from all of
                those servers at the same time, without going back to ask
                again. Speed becomes the servers added together rather than
                the fastest one. Play the trace and watch the metadata block
                go dark the moment real data starts moving.
              </p>
            ) : level >= 4 ? (
              <p>
                PowerStore and PowerMax put a controller in every byte's
                path, so its ceiling is the array's. Here the client takes a
                layout from the metadata server once, then reads its stripes
                straight from every data server named in it; the MDS is out
                of the path and restartable mid-read. Throughput sums across
                servers rather than capping at one. Play the trace: the
                metadata block is dark through every bulk phase, which the
                tests assert.
              </p>
            ) : (
              <p>
                The controller arrays in this repo, PowerStore and PowerMax,
                move every byte through a controller, and that controller's
                ceiling is the system's ceiling. PowerFlex and PowerScale
                refuse that bargain in their own ways, and a parallel file
                system refuses it here. The
                client asks the metadata server exactly one question — where
                do this file's stripes live? — and from then on reads straight
                from every data server at once, with the metadata server out
                of the path entirely. Throughput becomes the sum of the
                servers instead of the maximum of one. Play the trace and
                watch the metadata block go dark the moment real data starts
                moving.
              </p>
            )}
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
                <PlatformView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  overlay={
                    <>
                      <StripeLayer anatomy={anatomy} state={state} offset={2.5} />
                      <FlowLayer
                        paths={flowPaths}
                        state={state}
                        trace={trace}
                        offset={2.5}
                      />
                    </>
                  }
                />
              )}
              {anatomy && <SumBar state={state} />}
              {anatomy && (
                <FlowLegend paths={flowPaths} state={state} trace={trace} />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.phase === "feed" && <SmallFilesPanel />}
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
                Each pipe is as wide as one drawn server's share of the
                throughput, and its arrow points the way the data moves:
                towards the GPU racks on a read, towards the data servers on
                the checkpoint's write. The bar under the map adds the pipes
                up. Highlighted blocks are the parts doing work at this step. The
                metadata server lights only twice — at mount and when the
                layout is granted — and is dark through every phase that
                moves bulk data. Meanwhile all four data servers light
                together, because a striped read fans out to every one of
                them at once. Click a block to pin what it is; every block is
                described under Inside the rack, and the narrated walk-through
                is the Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <DataControls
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
            <DataCounters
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
