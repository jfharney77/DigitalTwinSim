import { useCallback, useEffect, useRef, useState } from "react";
import { fmtSpeed } from "./speed";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchCompose,
  fetchScenarios,
  fetchTour,
} from "./api";
import type { ScenarioInfo } from "./types";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { StageView } from "./components/StageView";
import { ComposeControls } from "./components/ComposeControls";
import { ComposeCounters } from "./components/ComposeCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type { ComposeState, StageAnatomy } from "./types";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 8; // cap how long the UI lingers on a slow stage (pacing only)
// The trace's cycle cost is the number of layer sites the resolver consulted
// (up to 32 here); four of them to a playback tick keeps the order visible.
const SITES_PER_TICK = 4;

type Page = "stage" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "stage";
}

// Deep-link into the trace: #step=N (clamped) or #phase=<name> (first
// matching state). Returns null when the hash names neither.
// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
// All of them fall through pageFromHash() and land on the trace page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [
  DEFAULT_SCENARIO,
  "broken-reference",
  "variants-and-payloads",
  "flattened-handoff",
  "inherits-and-specializes",
];

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

const PAGE_HASH: Record<Page, string> = {
  stage: "",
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
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (#anatomy/<regionId>, #usecases/<id>), and the
    // stage page keeps #step=/#phase= links. Leaving a sub-page for it
    // must clear its hash, or a reload would land back on the sub-page.
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) {
      // Coming back to the trace page keeps a chosen failure scenario in
      // the address bar, so the link stays shareable.
      window.location.hash =
        page === "stage" && scenario !== DEFAULT_SCENARIO
          ? `scenario=${scenario}`
          : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<StageAnatomy | null>(null);
  const [trace, setTrace] = useState<ComposeState[]>([]);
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
  // Bumped when a #tour/<stepId> link changes in an already-open tab, so the
  // player remounts on the step the reader asked for instead of sitting on
  // whichever beat it was already showing.
  const [tourRemount, setTourRemount] = useState(0);

  const timer = useRef<number | null>(null);
  // Apply a #step=/#phase= deep link only on the first successful load — a
  // reading-level refetch must not yank the cursor back.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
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
    let stale = false;
    Promise.all([fetchAnatomy(), fetchCompose(liveScenario)])
      .then(([an, cl]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(cl.trace);
        setViz(cl.viz ?? null);
        if (appliedFor.current !== liveScenario) {
          // Once per scenario: a reading-level refetch must not yank the
          // cursor back, but a new scenario is a new trace and starts from
          // the hash's step, or from zero.
          const start = initialStepFromHash(cl.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(start ?? 0);
          } else if (start !== null) {
            setCursor(start);
          }
          appliedFor.current = liveScenario;
          loadedOnce.current = true;
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, liveScenario, stop]);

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
      // Linger on the steps where composition did the most work, so the
      // cost of resolving a stage from many layers is visible.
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
        dwell.current = Math.min(
          Math.ceil((trace[next]?.cycleCost ?? 1) / SITES_PER_TICK),
          MAX_DWELL,
        );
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
      if (pageFromHash() === "stage") {
        const nextScenario = scenarioFromHash();
        if (nextScenario !== scenarioRef.current) {
          // A different trace: the fetch effect places the cursor once it
          // has the right steps to place it in.
          appliedFor.current = null;
          setScenario(nextScenario);
          return;
        }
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
        <h1>NVIDIA Omniverse</h1>
        <nav className="nav">
          <button
            className={page === "stage" ? "active" : ""}
            onClick={() => setPage("stage")}
          >
            The stage
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the composition
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Parts &amp; status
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
        {page === "stage" && (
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
              // StageView draws the map plus a margin and a row of labels.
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
                // The tour drives the same cursor the stage page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <StageView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  state={state}
                />
              )}
              aside={
                <>
                  {state && (
                    <>
                      <p className="tour-trace">
                        Compose trace: <strong>{state.label}</strong> · stage
                        ends t+{state.elapsedMinutes}m (illustrative)
                      </p>
                      {/* The figures the narration asks the reader to watch. */}
                      <p className="tour-trace">
                        Speed limit{" "}
                        {state.composedMaxSpeed === null
                          ? "—"
                          : `${fmtSpeed(state.composedMaxSpeed)} m/s`}{" "}
                        · opinions on it {state.opinions.length} · files
                        changed by a non-owner{" "}
                        {state.sourceLayersModifiedByOthers} · by their owner{" "}
                        {state.editsByOwner} · conversions between tools{" "}
                        {state.fileConversions}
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

      {page === "stage" && (
        <>
          <div className="an-hero">
            <h2>Nobody overwrites anybody&rsquo;s file</h2>
            <p>
              NVIDIA Omniverse is a set of libraries and a development kit for
              building simulations on OpenUSD, the open 3D scene format. What
              every Omniverse application reads is a stage, and a stage is not
              a file: it is worked out from many files, called layers, each
              written by one tool. When two layers disagree about a value the
              stronger one wins, and the weaker file is left exactly as it
              was. Play the trace and watch one number, a robot&rsquo;s speed
              limit, as a simulation tool sets it, a reviewer overrides it,
              and the override is switched off. Then read the file ledger:
              the count of files changed by anyone but their owner stays at
              zero.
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
                <StageView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state}
                />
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
              {state?.robots && (
                <div className="mini an-hint classes-hint">
                  On this trace the stage shows each robot with its speed
                  limit and grip force, and under each value the file and the
                  arc that supplied it. The class the robots inherit is drawn
                  above them and the base their grippers specialize below:
                  both are prims on the stage, not files in the stack, and
                  safety.usda is listed in the ledger, not drawn as a row. A
                  solid line means that opinion is the robot&rsquo;s value. A
                  dashed line means it reaches the robot and a stronger
                  opinion wins.
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step.
                Files are stacked strongest first, and each one that has an
                opinion on the speed limit shows it, so the column can be
                read top to bottom. A file that is shadowed, muted or not yet
                on the stage is drawn faded and never removed: it is still on
                disk, unchanged. At <em>override listed</em> three files hold
                three different values and the stage reads the top one. At{" "}
                <em>override muted</em> the earlier value is back and no file
                was written. Click a block to pin what it is; the full map
                lives under Inside the composition.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ComposeControls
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
            <ComposeCounters
              viz={viz}
              trace={trace}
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
                  title="Parts of the map"
                />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
