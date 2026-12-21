import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchAnatomy, fetchBounds, fetchPack, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { NodeView } from "./components/NodeView";
import { RackView } from "./components/RackView";
import { PackControls } from "./components/PackControls";
import { PackCounters } from "./components/PackCounters";
import { PackInputs } from "./components/PackInputs";
import { ComparisonTable } from "./components/ComparisonTable";
import { LossPanel } from "./components/LossPanel";
import { LevelControl } from "./components/LevelControl";
import { Legend, ThemeToggle, TourPlayer, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { TourResponse, Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  BoundRow,
  BoundsResponse,
  NodeAnatomy,
  PackResponse,
  PackState,
  ScenarioInfo,
} from "./types";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow step (pacing only)

type Page = "pack" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "pack";
}

const PAGE_HASH: Record<Page, string> = {
  pack: "",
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

// Trace-page deep links, alone or joined with "&":
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&step=N
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_+-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

// null means the backend's default scenario.
function scenarioFromHash(): string | null {
  return hashParams().scenario ?? null;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParams();
  if (step !== undefined && /^\d+$/.test(step)) {
    return Math.min(Number(step), states.length - 1);
  }
  if (phase !== undefined) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases, /#tour.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace plays on the trace page (#scenario=<id>); null is the default.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const pageRef = useRef(page);
  pageRef.current = page;

  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) {
      // Coming back to the trace page keeps the chosen scenario in the URL.
      window.location.hash =
        page === "pack" && scenarioRef.current ? `scenario=${scenarioRef.current}` : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<NodeAnatomy | null>(null);
  const [pack, setPack] = useState<PackResponse | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [bounds, setBounds] = useState<BoundsResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The server the reader failed, and in which scenario.
  const [failed, setFailed] = useState<{ scenario: string; server: number } | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const trace: PackState[] = pack?.trace ?? [];
  const viz: Viz | null = pack?.viz ?? null;
  const boundById = useMemo(
    () => new Map<string, BoundRow>((bounds?.rows ?? []).map((r) => [r.scenarioId, r])),
    [bounds],
  );

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace.
  const placedFor = useRef<string | null | undefined>(undefined);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<PackState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The tour is narrated against the default trace, whatever the trace page
  // was last showing.
  const liveScenario = page === "tour" ? null : scenario;

  // The trace is pure data from the backend engine; fetch it for the chosen
  // scenario and play it back here. The clock lives in the frontend.
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchPack(liveScenario)])
      .then(([an, pk]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setPack(pk);
        if (placedFor.current !== liveScenario) {
          placedFor.current = liveScenario;
          // On the tour page the tour owns the cursor.
          if (pageRef.current !== "tour") {
            setCursor(initialStepFromHash(pk.trace) ?? 0);
          }
        }
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  // The lower bound on every scenario's server count: one answer, refetched
  // only when the reading level changes its sentences. The page works
  // without it, so a failure here leaves the proof lines out.
  useEffect(() => {
    let stale = false;
    fetchBounds()
      .then((b) => {
        if (!stale) setBounds(b);
      })
      .catch(() => {
        if (!stale) setBounds(null);
      });
    return () => {
      stale = true;
    };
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

  const state = trace[Math.min(cursor, Math.max(trace.length - 1, 0))] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the steps that open a server, and on the fault.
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

  // The inputs panel and the comparison table: a new scenario is a new
  // trace, so playback stops and the URL says which one is showing.
  const choose = useCallback(
    (id: string) => {
      stop();
      setScenario(id);
      window.history.replaceState(null, "", `#scenario=${id}`);
    },
    [stop],
  );

  // In-app hash changes (the use-case page's buttons), the back button, and
  // a #scenario=/#step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      const nextPage = pageFromHash();
      setPage(nextPage);
      if (nextPage !== "pack") return;
      const next = scenarioFromHash();
      if (next !== scenarioRef.current) {
        // A new scenario is a new trace; the fetch places the cursor.
        stop();
        placedFor.current = undefined;
        setScenario(next);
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
  const target =
    state && state.targetServer !== null ? state.targetServer : null;
  // A server can be failed only once the fleet is packed.
  const failable = state?.phase === "packed";
  const scenarioId = pack?.scenario?.id ?? "";
  const failedServer =
    failable && failed?.scenario === scenarioId ? failed.server : null;

  return (
    <div className="app dell">
      <header>
        <h1>PowerEdge R570</h1>
        <nav className="nav">
          <button
            className={page === "pack" ? "active" : ""}
            onClick={() => setPage("pack")}
          >
            Sizing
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
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {page === "pack" && (
          <span className="sub">{state ? state.label : ""}</span>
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
              // NodeView draws 105 x 55: the map plus margins and labels.
              stageAspect={105 / 55}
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
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Packing trace: <strong>{state.label}</strong> · servers{" "}
                      {state.serverCount} · cores stranded {state.strandedCores} ·
                      memory stranded {state.strandedMemoryGb} GB · workloads
                      offline {state.workloadsOffline}
                    </p>
                  )}
                  {state && state.servers.length > 0 && <RackView state={state} />}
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

      {page === "pack" && (
        <>
          <div className="an-hero">
            <h2>{pack?.introTitle ?? ""}</h2>
            <p>{pack?.intro ?? ""}</p>
            <button
              className="primary pack-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {state && (
                <RackView
                  state={state}
                  failed={failedServer}
                  onFail={
                    failable
                      ? (server) =>
                          setFailed(
                            server === failedServer ? null : { scenario: scenarioId, server },
                          )
                      : undefined
                  }
                />
              )}
              {failable && (
                <LossPanel
                  loss={pack?.losses?.find((l) => l.server === failedServer) ?? null}
                  note={pack?.lossNote ?? ""}
                />
              )}
              <h3 className="pack-map-title">
                {target !== null
                  ? `Inside server ${target}`
                  : "Inside one R570"}
              </h3>
              {anatomy && (
                <NodeView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="pack-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={cursor} />
              <ComparisonTable
                rows={pack?.comparison ?? []}
                bounds={boundById}
                current={pack?.scenario?.id ?? null}
                onChoose={choose}
              />
              <div className="mini an-hint">
                The tiles above are the servers opened so far, with a bar for
                each of the four limits the engine packs against. The map is
                one server: the lit blocks are the parts with power on the
                server this step touched, and an accelerator position lights
                when a card fills it. Nothing is lit once a server has lost
                power. The server&apos;s limits are Dell&apos;s; the
                workloads and every wattage are illustrative. Click a block
                to pin what it is; the full description lives under Inside
                the server.
              </div>
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
            </div>
          </div>

          <aside className="controls">
            <PackControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? ""}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <PackInputs
              scenario={pack?.scenario ?? null}
              scenarios={scenarios}
              onChoose={choose}
            />
            <PackCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              bound={boundById.get(pack?.scenario?.id ?? "") ?? null}
              boundNote={bounds?.note ?? ""}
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
