import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchJoin, fetchPace, fetchScenarios, fetchTour } from "./api";
import {
  DEFAULT_SCENARIO,
  PACED_SCENARIO,
  initialStep,
  scenarioFromHash,
  scenarioHash,
  shareFromHash,
} from "./scenarioHash";
import { AnatomyPage } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ChassisView } from "./components/ChassisView";
import { JoinControls } from "./components/JoinControls";
import { JoinCounters } from "./components/JoinCounters";
import { PacePanel } from "./components/PacePanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { readout } from "./chassisGlyphs";
import type {
  ChassisAnatomy,
  JoinState,
  PacedPlan,
  PaceResponse,
  RegionKind,
  ScenarioInfo,
} from "./types";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "join" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "join";
}

const PAGE_HASH: Record<Page, string> = {
  join: "",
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

// The ChassisView frame is (100 + 2*2.5) x (70 + 2*2.5 + 4): the outline plus
// the orientation labels, so the tour stage keeps that ratio.
const STAGE_ASPECT = 105 / 79;

// Deep-link into the trace: /#step=N, /#phase=<name>, and either after
// #scenario=<id>& (see scenarioHash.ts). An unmatched hash starts at 0.
function initialStepFromHash(states: { phase: string }[]): number | null {
  return initialStep(window.location.hash, states);
}

// Keep in sync with KIND_STYLE in ChassisView.tsx.

const KIND_LABEL: Record<RegionKind, string> = {
  storage: "NVMe drive bays",
  nvram: "persistent write cache",
  cpu: "node CPU",
  memory: "node DIMMs",
  io: "front-end ports",
  power: "power supply",
  cooling: "fan pack",
  battery: "battery backup (vault)",
  management: "management ports",
  board: "boards & cluster network",
};

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace the join page plays (DCI-314); the tour always plays the
  // default, because its cursors point into that trace.
  const [scenario, setScenario] = useState<string>(() =>
    scenarioFromHash(window.location.hash),
  );
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  // The pace panel's slider: the copy's share of the prior array, null for
  // the cap. The paced scenario plays at it; the default trace ignores it.
  const [share, setShare] = useState<number | null>(() =>
    shareFromHash(window.location.hash),
  );
  const shareRef = useRef(share);
  shareRef.current = share;
  const liveShare = liveScenario === PACED_SCENARIO ? share : null;
  const [plan, setPlan] = useState<PacedPlan | null>(null);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (e.g. #anatomy/<regionId>).
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) {
      // Coming back to the join page keeps a chosen scenario in the hash.
      window.location.hash =
        page === "join"
          ? scenarioHash(scenarioRef.current, shareRef.current)
          : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ChassisAnatomy | null>(null);
  const [trace, setTrace] = useState<JoinState[]>([]);
  const traceRef = useRef<JoinState[]>([]);
  traceRef.current = trace;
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
  // Apply a #step=/#phase= deep link once per scenario, so a reading-level
  // refetch does not yank the cursor back but a new trace starts fresh.
  const hashApplied = useRef<string | null>(null);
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
    Promise.all([fetchAnatomy(), fetchJoin(liveScenario, liveShare)])
      .then(([an, jn]) => {
        setAnatomy(an);
        setTrace(jn.trace);
        setViz(jn.viz ?? null);
        setPlan(jn.pace ?? null);
        if (hashApplied.current !== liveScenario) {
          const first = hashApplied.current === null;
          hashApplied.current = liveScenario;
          const start = initialStepFromHash(jn.trace);
          if (start !== null) setCursor(start);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => {
        // A link to a scenario or share the backend refuses plays the default.
        if (liveScenario !== DEFAULT_SCENARIO) {
          setScenario(DEFAULT_SCENARIO);
          setShare(null);
        } else setError(String(e));
      });
  }, [level, liveScenario, liveShare]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([]));
  }, [level]);

  // The pace estimate (DCI-314) sits beside the trace and never drives it;
  // if it cannot be read, the trace page simply has no pace panel.
  const [pace, setPace] = useState<PaceResponse | null>(null);
  useEffect(() => {
    fetchPace()
      .then(setPace)
      .catch(() => setPace(null));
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

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    // restart if finished
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the live rebalance) so their real-world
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

  const reset = useCallback(() => {
    stop();
    setCursor(0);
  }, [stop]);

  // Follow hash changes made outside the nav (the use-case page's "Go
  // deeper" buttons, the browser's back button, a pasted #phase= link).
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const next = scenarioFromHash(window.location.hash);
      if (pageFromHash() === "join" && next !== scenarioRef.current) {
        stop();
        setShare(shareFromHash(window.location.hash));
        setScenario(next);
        return;
      }
      if (next === PACED_SCENARIO) {
        setShare(shareFromHash(window.location.hash));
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

  // The picker: a new scenario is a new trace, so playback stops and the
  // cursor goes back to the start.
  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      setScenario(id);
      window.history.replaceState(
        null,
        "",
        scenarioHash(id, shareRef.current) ||
          window.location.pathname + window.location.search,
      );
    },
    [stop],
  );
  // The slider: while the paced scenario plays, its trace follows the share
  // and the cursor stays on its step (every paced trace has the same steps).
  const chooseShare = useCallback((next: number) => {
    setShare(next);
    if (scenarioRef.current === PACED_SCENARIO) {
      window.history.replaceState(null, "", scenarioHash(PACED_SCENARIO, next));
    }
  }, []);
  const current = scenarios.find((sc) => sc.id === scenario);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>PowerStore Elite</h1>
        <nav className="nav">
          <button
            className={page === "join" ? "active" : ""}
            onClick={() => setPage("join")}
          >
            Cluster join
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the cluster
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
        {page === "join" && (
          <span className="sub">{state ? state.label : "—"}</span>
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
              stageAspect={STAGE_ASPECT}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the join page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ChassisView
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
                      Join trace: <strong>{state.label}</strong> · downtime{" "}
                      {state.downtimeSeconds} s · {state.iopsThousands}K IOPS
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

      {page === "join" && (
        <>
          <div className="an-hero">
            <h2>The modernization that isn't a project</h2>
            {current && current.id !== DEFAULT_SCENARIO && (
              <p className="scenario-banner">
                Playing: {current.name}.{" "}
                {plan && (
                  <>
                    The copy takes {plan.copySharePct}% of the prior array and
                    about {plan.copyHours} hours.{" "}
                  </>
                )}
                The scenario picker beside the map switches back to the default
                trace.
              </p>
            )}
            <p>
              PowerStore Elite's signature move is not a boot sequence — it
              is a cluster join. An array a company already owns keeps
              serving while the new Elite appliance wakes beside it, joins
              its cluster, links up over the cluster network, and moves the
              volumes across one at a time, each switching its hosts to the
              Elite as it arrives. Once all have moved, performance triples
              (Dell's claim), and the old array takes a second job instead of a
              skip. Play the trace and watch the downtime counter — it
              never leaves zero.
            </p>
            <button
              className="primary join-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ChassisView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state}
                  baselineIops={trace[0]?.iopsThousands}
                />
              )}
              {state && trace.length > 0 && (
                <p className="mini chassis-readout">
                  {readout(state, trace[0].iopsThousands)} The share moved is
                  drawn from the trace's clock at a constant copy rate, not
                  from a measured migration.
                </p>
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
                Highlighted blocks are the parts doing work at this step.
                The gauge in each drive bay is the share of the estate's
                volumes held there, each line from the hosts tab ends at
                ports that are serving volumes, and the bar under the cluster
                network is served IOPS against the starting baseline, which
                the trace keeps above 85 % (the bar's extension past the baseline
                is not to scale).
                The top band is the prior-generation array, the bottom band
                is the Elite, and the thin strip between them is the
                cluster network. Click a block to pin what it is; every
                part is described under Inside the cluster, and the Guided
                tour narrates the join beat by beat.
              </div>
              {pace && (
                <PacePanel
                  pace={pace}
                  share={share ?? pace.capPct}
                  onShare={chooseShare}
                  playing={scenario === PACED_SCENARIO}
                  onPlay={(on) =>
                    chooseScenario(on ? PACED_SCENARIO : DEFAULT_SCENARIO)
                  }
                />
              )}
            </div>
          </div>

          <aside className="controls">
            <JoinControls
              scenarios={scenarios}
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
            <JoinCounters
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
