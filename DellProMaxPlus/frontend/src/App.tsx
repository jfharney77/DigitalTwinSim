import { FlowLayer, FlowLegend, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchContext, fetchInference, fetchTour } from "./api";
import { ContextPanel, choiceFrom, contextMode } from "./components/ContextPanel";
import type { ContextChoice } from "./components/ContextPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DeviceView } from "./components/DeviceView";
import { InferenceControls } from "./components/InferenceControls";
import { InferenceCounters } from "./components/InferenceCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ContextResponse, DeviceAnatomy, InferenceState } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "inference" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "inference";
}

// Deep-link into the trace: /#step=N or /#phase=<name>. Returns the starting
// cursor, or null when the hash matches neither pattern (or names an unknown
// phase) — in which case playback starts at 0 as before.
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
  inference: "",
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

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (e.g. #anatomy/<regionId>, #step=N).
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<DeviceAnatomy | null>(null);
  const [trace, setTrace] = useState<InferenceState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  // Context that fits beside the weights: its own fetch, never the trace's.
  const [context, setContext] = useState<ContextResponse | null>(null);
  const [choice, setChoice] = useState<ContextChoice | null>(null);
  useEffect(() => {
    fetchContext()
      .then((c) => {
        setContext(c);
        setChoice((old) => old ?? choiceFrom(c));
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply a #step=/#phase= deep link only on the first successful trace load,
  // so a reading-level refetch does not yank the cursor back.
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
    Promise.all([fetchAnatomy(), fetchInference()])
      .then(([an, inf]) => {
        setAnatomy(an);
        setTrace(inf.trace);
        setViz(inf.viz ?? null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(inf.trace);
          if (start !== null) setCursor(start);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled server-side).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  // Follow hash changes after load: the back button, the in-page "see where
  // these parts live" links, and a pasted #step=/#phase= deep link.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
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
      // Linger on long stages (moving 61 GB of weights) so their real-world
      // cost is visible.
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

  // The trace is fully materialised, so walking back is a cursor decrement.
  // Comparing a step with the one before it should not mean replaying from
  // the start — the last two steps differ by one number, and that is the
  // whole point of the offline step.
  const stepBack = useCallback(() => {
    stop();
    setCursor((c) => Math.max(c - 1, 0));
  }, [stop]);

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

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro Max 16 Plus</h1>
        <nav className="nav">
          <button
            className={page === "inference" ? "active" : ""}
            onClick={() => setPage("inference")}
          >
            Inference in motion
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the machine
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
        {page === "inference" && (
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
              stageAspect={(tour.mapWidth + 5) / (tour.mapHeight + 9)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the inference page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <DeviceView
                  anatomy={anatomy}
                  active={stage.lit}
                  linkBusy={(state?.linkGbps ?? 0) > 0}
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
                      Inference trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s · link {state.linkGbps} Gb/s
                      (illustrative)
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

      {page === "inference" && (
        <>
          <div className="an-hero">
            <h2>The weights never move</h2>
            {level <= 2 ? (
              <p>
                Most AI hardware is about moving data quickly. The card
                inside this laptop does the opposite: it moves the model
                once and then never again. The card is a discrete NPU, a
                separate chip built only to run AI models, and it has 64 GB
                of memory of its own. A very large language model is
                prepared for the card ahead of time, copied into that
                memory across the one connector between laptop and card
                (called PCIe), and from then on it stays put. Play the
                sequence and watch the PCIe traffic counter: it jumps while
                the model loads and reads zero for every step where the
                model is answering. The last step unplugs the network, and
                nothing happens.
              </p>
            ) : level >= 4 ? (
              <p>
                Discrete NPU, 64 GB card-local memory. A 109B-parameter
                model is compiled ahead of time, crosses PCIe once, and
                stays resident. Link traffic is nonzero during load only;
                the final step pulls the network and no counter moves.
              </p>
            ) : (
            <p>
              Every other accelerator in this repo is a story about
              transfer. The XE9712 fuses 72 GPUs so gradients can cross
              between them at 1.8 TB/s; a lossless fabric carries traffic
              between racks; a parallel file system answers a read from four
              servers at once. All of them are fighting the same fight — the
              data is somewhere else, and getting it here is the problem. A
              discrete NPU with 64 GB of its own memory declines the fight.
              A 109-billion-parameter model is compiled once, streamed
              across PCIe once, and then it is simply there. Play the trace
              and watch the link counter: it spikes during load and reads
              zero for every step of actual inference. The last step is
              disconnecting the network, and nothing happens.
            </p>
            )}
            <button
              className="primary inference-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <DeviceView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  linkBusy={(state?.linkGbps ?? 0) > 0}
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
              {anatomy && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.phase === "resident" && context && choice && (
                <div className="poweron-desc context-note">
                  {contextMode(context, choice)?.note}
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
                {level <= 2 ? (
                  <>
                    Highlighted blocks are the parts doing work at this
                    step. Two moments are worth pausing on. At{" "}
                    <em>load</em>, the dashed path lights up and the 61 GB
                    model crosses from the laptop side to the card: the
                    slowest thing the machine will do all day, and a cost
                    paid once per model, not once per question. At{" "}
                    <em>decode</em>, when the answer is being written,
                    notice what has gone dark: the main processor, its
                    memory and the drive. All the work is on the card's
                    side of the line. Click a block to pin what it is; the
                    full parts list lives under Inside the machine, and the
                    narrated walk-through is under Guided tour.
                  </>
                ) : level >= 4 ? (
                  <>
                    Lit blocks are active at this step. The dashed weights
                    path is heavy during <em>load</em> only; from{" "}
                    <em>decode</em> on, no host region is lit. Click a block
                    to pin it; parts list under Inside the machine,
                    narration under Guided tour.
                  </>
                ) : (
                  <>
                    Highlighted blocks are the parts doing work at this
                    step. Two moments are worth pausing on. At{" "}
                    <em>load</em>, the dashed path lights up and 61 GB
                    crosses the boundary — the slowest thing the machine
                    will do all day, and a cost paid once per model rather
                    than once per prompt. At <em>decode</em>, notice what
                    has gone dark: the CPU, the system memory, the SSD. The
                    whole computation is on one side of the line. Click a
                    block to pin what it is; the full parts list lives under
                    Inside the machine, and the narrated walk-through is
                    under Guided tour.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <InferenceControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onStepBack={stepBack}
              canStepBack={cursor > 0}
              onReset={reset}
            />
            <InferenceCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {context && choice && (
              <ContextPanel data={context} choice={choice} onChoice={setChoice} />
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
