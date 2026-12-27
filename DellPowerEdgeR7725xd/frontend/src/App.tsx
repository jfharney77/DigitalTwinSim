import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchBandwidth, fetchIngest, fetchScenarios, fetchTour } from "./api";
import { LedgerPanel } from "./components/LedgerPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { PlaybackControls } from "./components/PlaybackControls";
import { BandwidthCounters } from "./components/BandwidthCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BandwidthResponse,
  BandwidthState,
  IngestResponse,
  IngestState,
  ReplicaNetwork,
  ScenarioInfo,
  ServerAnatomy,
} from "./types";
import { IngestCounters, IngestPanel } from "./components/IngestPanel";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "bandwidth" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "bandwidth";
}

const PAGE_HASH: Record<Page, string> = {
  bandwidth: "",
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

const DEFAULT_SCENARIO = "local-rebuild";
const INGEST_SCENARIO = "ingest";

// The write path's two controls, from #scenario=ingest&copies=3&network=separate.
function copiesFromHash(): number {
  return /[#&]copies=3(&|$)/.test(window.location.hash) ? 3 : 2;
}
function networkFromHash(): ReplicaNetwork {
  return /[#&]network=separate(&|$)/.test(window.location.hash) ? "separate" : "shared";
}
function ingestHash(copies: number, network: ReplicaNetwork): string {
  return `#scenario=${INGEST_SCENARIO}&copies=${copies}&network=${network}`;
}

// #scenario=<id>, optionally followed by &step=N or &phase=<name>.
function scenarioFromHash(): string | null {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m && m[1] !== DEFAULT_SCENARIO ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash
    .replace(/^#scenario=[a-z0-9-]+&/i, "#")
    .replace(/(copies|network)=[a-z0-9]+&/gi, "");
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
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [response, setResponse] = useState<BandwidthResponse | IngestResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [copies, setCopies] = useState<number>(copiesFromHash);
  const [network, setNetwork] = useState<ReplicaNetwork>(networkFromHash);
  const level = useLevel();
  // The tour narrates the read trace, so it never plays the write path's.
  const wanted = page === "tour" && scenario === INGEST_SCENARIO ? null : scenario;
  // What was loaded decides what is drawn: a request in flight keeps the old one.
  const ingest = response && "kind" in response ? response : null;
  const ledger = response && !("kind" in response) ? response : null;
  const trace: (BandwidthState | IngestState)[] = response?.trace ?? [];
  const viz: Viz | null = response?.viz ?? null;

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<(BandwidthState | IngestState)[]>([]);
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
    let current = true; // a slower, older answer must not overwrite a newer one
    const answer: Promise<BandwidthResponse | IngestResponse> =
      wanted === INGEST_SCENARIO ? fetchIngest(copies, network) : fetchBandwidth(wanted);
    Promise.all([fetchAnatomy(), answer, fetchScenarios()])
      .then(([an, po, sc]) => {
        if (!current) return;
        setScenarios(sc);
        setResponse(po);
        setError(null);
        setAnatomy(an);
        // The write path is shorter than the read trace.
        setCursor((c) => Math.min(c, po.trace.length - 1));
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => current && setError(String(e)));
    return () => {
      current = false;
    };
  }, [level, wanted, copies, network]);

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
      // Linger on long stages (the kernel sorting pages) so their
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

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      if (pageFromHash() === "bandwidth") {
        setScenario(scenarioFromHash());
        setCopies(copiesFromHash());
        setNetwork(networkFromHash());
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

  const readState = state && "driveSideGbps" in state ? state : null;
  const writeState = state && "clientWriteGbps" in state ? state : null;

  const chooseWrite = (c: number, n: ReplicaNetwork) => {
    stop();
    setCopies(c);
    setNetwork(n);
    window.history.replaceState(null, "", ingestHash(c, n));
  };

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerEdge R7725xd</h1>
        <nav className="nav">
          <button
            className={page === "bandwidth" ? "active" : ""}
            onClick={() => setPage("bandwidth")}
          >
            Bandwidth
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
        {page === "bandwidth" && (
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
              // ServerView draws 105 x 70: the map plus margins and labels.
              stageAspect={105 / 70}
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
                <ServerView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  failed={new Set(state?.failedRegions ?? [])}
                />
              )}
              aside={
                <>
                  {readState && (
                    <p className="tour-trace">
                      Trace: <strong>{readState.label}</strong> · drives could read{" "}
                      {readState.driveSideGbps} GB/s · on the wire {readState.wireGbps} GB/s ·
                      ratio {readState.driveToWireRatio.toFixed(2)}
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

      {page === "bandwidth" && (
        <>
          <div className="an-hero">
            <h2>{response?.introTitle ?? ""}</h2>
            <p>{response?.intro ?? ""}</p>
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
                <ServerView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  failed={new Set(state?.failedRegions ?? [])}
                  flows={writeState ?? undefined}
                />
              )}
              {scenarios.length > 1 && (
                <div className="scenario-picker" role="group" aria-label="Scenario">
                  {scenarios.map((s) => {
                    const id = s.id === DEFAULT_SCENARIO ? null : s.id;
                    return (
                      <button
                        key={s.id}
                        className={scenario === id ? "active" : ""}
                        aria-pressed={scenario === id}
                        title={s.summary}
                        onClick={() => {
                          stop();
                          setScenario(id);
                          window.history.replaceState(
                            null,
                            "",
                            id === INGEST_SCENARIO
                              ? ingestHash(copies, network)
                              : id
                                ? `#scenario=${id}`
                                : window.location.pathname,
                          );
                        }}
                      >
                        {s.name}
                      </button>
                    );
                  })}
                </div>
              )}
              {scenario === INGEST_SCENARIO && (
                <div className="write-controls">
                  <div className="scenario-picker" role="group" aria-label="Copies kept">
                    {[2, 3].map((c) => (
                      <button
                        key={c}
                        className={copies === c ? "active" : ""}
                        aria-pressed={copies === c}
                        onClick={() => chooseWrite(c, network)}
                      >
                        {c} copies
                      </button>
                    ))}
                  </div>
                  <div className="scenario-picker" role="group" aria-label="Replica network">
                    {(["shared", "separate"] as const).map((n) => (
                      <button
                        key={n}
                        className={network === n ? "active" : ""}
                        aria-pressed={network === n}
                        onClick={() => chooseWrite(copies, n)}
                      >
                        {n === "shared" ? "One shared network" : "Separate replica network"}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {ledger && <LedgerPanel ledger={ledger} state={readState} />}
              {ingest && <IngestPanel ingest={ingest} state={writeState} />}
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
                Highlighted blocks are the parts doing work at this step; a
                dashed outline is the failed drive.{ingest && " The arrows on the network cards are data going into the server (down) and out of it (up)."} The dashed lines from the
                drives to the processors are a question, not wiring: see the
                lane count below the map. Click a block to pin what it is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <PlaybackControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              longest={ingest ? "The full wire" : undefined}
            />
            {ingest ? (
              <IngestCounters state={writeState} stepIndex={cursor} stepCount={trace.length} />
            ) : (
              <BandwidthCounters
                state={readState}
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
