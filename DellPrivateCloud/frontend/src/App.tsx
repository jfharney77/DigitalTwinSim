import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchCloud, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { StackView } from "./components/StackView";
import { WavePanel } from "./components/WavePanel";
import { CutoverPanel } from "./components/CutoverPanel";
import { CloudControls } from "./components/CloudControls";
import { CloudCounters } from "./components/CloudCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type { CloudAnatomy, CloudState, HostStrip } from "./types";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "estate" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "estate";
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
  estate: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read at load, and
// again on every hashchange — pasting a second tour link into an open tab
// must move the player, not leave it on the beat it was already showing.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (#anatomy/<regionId>, #usecases/<id>), and the
    // estate keeps #step=/#phase= links. Leaving a sub-page for the estate
    // must clear its hash, or a reload would land back on the sub-page.
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<CloudAnatomy | null>(null);
  const [trace, setTrace] = useState<CloudState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [hostStrip, setHostStrip] = useState<HostStrip | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  // Bumped when a #tour/<stepId> link changes in an already-open tab, so the
  // player remounts on the step the reader asked for instead of sitting on
  // whichever beat it was already showing.
  const [tourRemount, setTourRemount] = useState(0);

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

  // The trace is pure data from the backend engine; fetch it and play it
  // back here — the clock lives in the frontend, never in the engine.
  // Re-fetches when the reading level changes: the step count and every
  // number are identical across levels, so the cursor is deliberately left
  // alone and the reader stays on the step they were reading.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchCloud()])
      .then(([an, cl]) => {
        setAnatomy(an);
        setTrace(cl.trace);
        setViz(cl.viz ?? null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(cl.trace);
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

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const traceRef = useRef(trace);
  traceRef.current = trace;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (cross-hypervisor migration) so their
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

  // Follow the hash after load: in-page links (the use-case page's "Go
  // deeper" buttons), the back button, and a #step=/#phase= link typed into
  // an open tab all change the hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const stepId = tourStepFromHash();
      if (stepId !== null && stepId !== tourStart.current) {
        tourStart.current = stepId;
        setTourRemount((n) => n + 1);
      }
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
        <h1>Dell Private Cloud</h1>
        <nav className="nav">
          <button
            className={page === "estate" ? "active" : ""}
            onClick={() => setPage("estate")}
          >
            The estate
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the stack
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
        {page === "estate" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedMinutes}m` : "—"}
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
              key={`tour-${tourRemount}`}
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              // StackView draws the map plus a margin and a row of labels.
              stageAspect={
                (tour.mapWidth + 5) / (tour.mapHeight + 5 + 4)
              }
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the estate page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <StackView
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
                    <>
                      <p className="tour-trace">
                        Cloud trace: <strong>{state.label}</strong> · stage
                        ends t+{state.elapsedMinutes}m (illustrative)
                      </p>
                      {/* The figures the narration asks the reader to watch. */}
                      <p className="tour-trace">
                        Compute {state.computeUnits} · storage{" "}
                        {state.storageTb} TB · hypervisors{" "}
                        {state.hypervisorsActive} · workloads {state.workloads}
                        {" "}· control planes {state.controlPlanes} · service
                        downtime {state.workloadDowntimeSeconds}s
                      </p>
                    </>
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

      {page === "estate" && (
        <>
          <div className="an-hero">
            <h2>You can change your mind</h2>
            <p>
              The VxRail twin models the opposite bargain.
              Hyperconverged infrastructure fused compute and storage into
              one node and bought real simplicity with that coupling — but
              you scale in fixed ratios whether or not the ratio suits you,
              and the software stack becomes a commitment for the life of
              the estate. Disaggregation un-buys the coupling and keeps the
              simplicity, because one control plane now does what the fused
              node used to. Play the trace and watch two moments: storage
              doubles without a single server being added, and a second
              hypervisor appears without a service going down or an operator
              gaining a second console.
            </p>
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
                <StackView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  hostStrip={state?.phase === "switch" ? hostStrip : null}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.phase === "switch" && (
                <WavePanel level={level} onStrip={setHostStrip} />
              )}
              {state?.phase === "switch" && <CutoverPanel level={level} />}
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
                Note that unused hypervisor slots are dimmed rather than
                hidden — the empty slots <em>are</em> the product, since an
                option not taken is still an option. At{" "}
                <em>storage added</em>, compare the two pool figures in the
                panel: capacity doubles and the compute count does not move.
                At <em>migration</em>, a second slot lights while the
                workload count, the service downtime counter, and the control-plane
                count all hold still. Click a block to pin what it is; the
                full map lives under Inside the stack.
              </div>
            </div>
          </div>

          <aside className="controls">
            <CloudControls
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
            <CloudCounters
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
                  title="Layers"
                />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
