import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchAnatomy, fetchConsolidate, fetchFault, fetchScenarios, fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { NodeView } from "./components/NodeView";
import { ConsolidateControls } from "./components/ConsolidateControls";
import { ConsolidateCounters } from "./components/ConsolidateCounters";
import { FallbackPanel } from "./components/FallbackPanel";
import { FaultCounters } from "./components/FaultCounters";
import { HEALTHY, ScenarioPanel } from "./components/ScenarioPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  ConsolidateState,
  FaultResponse,
  MapState,
  NodeAnatomy,
  Scenario,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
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

// The landing page's hash: #scenario=<id>&dimm=128&step=N (or &phase=<name>),
// every part optional. These fall through pageFromHash() to the default page.
function hashParts(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.slice(1).split("&")) {
    const m = part.match(/^(scenario|dimm|step|phase)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function simHash(): { scenario: string; dimm: string } {
  const h = hashParts();
  return { scenario: h.scenario ?? HEALTHY, dimm: h.dimm === "128" ? "128" : "256" };
}

// #step=N / #phase=<name> deep-links start playback at a chosen step.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParts();
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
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

  const [anatomy, setAnatomy] = useState<NodeAnatomy | null>(null);
  const [trace, setTrace] = useState<ConsolidateState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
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
  // A #step=/#phase= deep link is applied once, when its trace has arrived —
  // a reading-level refetch must not yank the cursor back.
  const stepPending = useRef(true);
  const [hashTick, setHashTick] = useState(0);
  // Which trace is playing: the consolidation, or a fault after it.
  const [{ scenario, dimm }, setSim] = useState(simHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [fault, setFault] = useState<(FaultResponse & { key: string }) | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const faultKey = `${scenario}:${scenario === HEALTHY ? "" : dimm}`;
  const failing = scenario !== HEALTHY;
  const faultNow = failing && fault?.key === faultKey ? fault : null;
  // The tour narrates the consolidation, whatever the trace page last showed.
  const shown: MapState[] =
    failing && page !== "tour" ? (faultNow?.trace ?? []) : trace;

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
    Promise.all([fetchAnatomy(), fetchConsolidate()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic);
        setIntro({ title: po.introTitle, body: po.intro });
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchScenarios().then(setScenarios).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    if (!failing) return;
    let stale = false;
    fetchFault(scenario, dimm)
      .then((r) => !stale && setFault({ ...r, key: faultKey }))
      .catch((e) => {
        if (stale) return;
        // A mistyped deep link: fall back to the consolidation.
        if (String(e).includes("404")) window.location.hash = "";
        else setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, scenario, dimm]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!stepPending.current || shown.length === 0) return;
    stepPending.current = false;
    const s = initialStepFromHash(shown);
    if (s !== null) setCursor(s);
  }, [shown, hashTick]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = shown[cursor] ?? null;
  const done = cursor >= shown.length - 1 && shown.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || shown.length === 0) return;
    setCursor((c) => (c >= shown.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the bulk move) so their
      // real-world cost is visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= shown.length - 1) {
          stop();
          return shown.length - 1;
        }
        dwell.current = Math.min(shown[next]?.cycleCost ?? 1, MAX_DWELL);
        return next;
      });
    };
    const ms = Math.max(40, 600 / speedRef.current);
    timer.current = window.setInterval(tick, ms);
  }, [shown, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, shown.length - 1));
  }, [shown, stop]);

  const reset = useCallback(() => {
    stop();
    setCursor(0);
  }, [stop]);

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      const next = simHash();
      setPage(pageFromHash());
      setSim(next);
      const parts = hashParts();
      const jumps = parts.step !== undefined || parts.phase !== undefined;
      const switched = next.scenario !== scenarioRef.current;
      // Opening the tour leaves the cursor to the tour.
      if (switched && pageFromHash() !== "tour") setCursor(0);
      if (jumps || switched) stop();
      stepPending.current = jumps;
      setHashTick((t) => t + 1);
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
        <h1>PowerEdge R9825</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Consolidation
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The row and the server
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
        {page === "poweron" && (
          <span className="sub">
            {state ? `${state.label} · hour ${state.elapsedHours}` : "—"}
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
              // NodeView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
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
                <NodeView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  state={state ?? undefined}
                />
              )}
              aside={
                <>
                  {trace[cursor] && state && (
                    <p className="tour-trace">
                      Consolidation trace: <strong>{state.label}</strong> ·
                      hour {state.elapsedHours} (illustrative) · old row{" "}
                      {state.workloadsOnOld} · R9825 {state.workloadsOnNew} ·
                      stranded {state.workloadsStranded} · retired{" "}
                      {state.oldServersRetired} of 13 · {state.totalWatts.toLocaleString()} W ·{" "}
                      {state.rackUnitsOccupied}U
                    </p>
                  )}
                  {(state?.phase === "migrate" || state?.phase === "soak") && (
                    <button
                      onClick={() => {
                        window.location.hash = "fallback";
                      }}
                    >
                      How long to keep the way back
                    </button>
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

      {page === "poweron" && (
        <>
          <div className="an-hero">
            <h2>{(failing ? faultNow?.introTitle : intro?.title) ?? ""}</h2>
            <p>{(failing ? faultNow?.intro : intro?.body) ?? ""}</p>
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
                <NodeView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state ?? undefined}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceViz
                viz={failing ? (faultNow?.viz ?? null) : viz}
                trace={shown}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {failing ? (
                <div className="mini an-hint">
                  The old row has been pulled. The opened-up R9825 is the one
                  that survives when there are two; the second is the small box
                  above the to-scale footprint. Filled squares are workloads
                  running, outlined ones are down.
                </div>
              ) : (
              <div className="mini an-hint">
                Highlighted blocks have power at this step. On the left is
                the old row, thirteen 2U servers; in the middle the network;
                on the right the R9825, opened up, and below it the same
                server as a small box at the old row&apos;s scale. Watch the
                old row stay lit after it is empty: a drained server is not a
                retired one. While it is the way back it is dashed, with an
                ember. Each small square is a workload, and each filled cell
                on a processor is a committed core; a move is drawn per step,
                not at real speed. The R9825&apos;s figures are Dell&apos;s; the old
                row, the order of the project, watts and hours are this
                twin&apos;s and illustrative. Click a block to pin what it is;
                the full tour lives under Guided tour.
              </div>
              )}
            </div>
            {!failing && <FallbackPanel level={level} />}
          </div>

          <aside className="controls">
            <ScenarioPanel scenarios={scenarios} scenario={scenario} dimm={dimm} />
            <ConsolidateControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              note={
                failing
                  ? "A fixed trace computed by the backend; Run only plays it back. The hours are illustrative."
                  : undefined
              }
            />
            {failing ? (
              <FaultCounters
                state={faultNow?.trace[cursor] ?? null}
                stepIndex={cursor}
                stepCount={shown.length}
              />
            ) : (
              <ConsolidateCounters
                state={trace[cursor] ?? null}
                arithmetic={arithmetic}
                stepIndex={cursor}
                stepCount={trace.length}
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
