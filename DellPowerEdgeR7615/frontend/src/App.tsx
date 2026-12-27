import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  STORY_SCENARIO,
  fetchAnatomy,
  fetchAssemble,
  fetchOptions,
  fetchPopulation,
  fetchScenarios,
  fetchTour,
  fetchVerdict,
} from "./api";
import { DimmStrip } from "./components/DimmStrip";
import { PopulationCounters } from "./components/PopulationCounters";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { BuildControls } from "./components/BuildControls";
import { AssembleCounters, VerdictPanel } from "./components/AssembleCounters";
import { buildFromHash, buildHash } from "./buildHash";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  AssembleState,
  BuildRequest,
  BuildVerdict,
  Options,
  PopulationState,
  ScenarioInfo,
  ServerAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "assemble" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "assemble";
}

const PAGE_HASH: Record<Page, string> = {
  assemble: "",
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

// #scenario=<id> picks the failure trace; #scenario=<id>&step=N or &phase=<name>
// starts it part way through.
function scenarioFromHash(): string {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m ? m[1] : STORY_SCENARIO;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash.replace(/^#scenario=[a-z0-9-]+&/i, "#");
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
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure story in the URL.
    const want =
      page === "assemble" && scenario !== STORY_SCENARIO ? `scenario=${scenario}` : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page, scenario]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<(AssembleState | PopulationState)[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  // The tour always narrates the story trace.
  const liveScenario = page === "tour" ? STORY_SCENARIO : scenario;
  // Which scenario the loaded trace belongs to: the two have different states.
  const [traceScenario, setTraceScenario] = useState<string>(STORY_SCENARIO);
  const [options, setOptions] = useState<Options | null>(null);
  // The build picked on the page; null until options arrive or a hash names one.
  const [picked, setPicked] = useState<BuildRequest | null>(() => buildFromHash(window.location.hash));
  const [verdict, setVerdict] = useState<BuildVerdict | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace.
  const appliedFor = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<(AssembleState | PopulationState)[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  useEffect(() => {
    fetchOptions()
      .then(setOptions)
      .catch((e) => setError(String(e)));
  }, []);

  const current: BuildRequest | null = picked ?? (options ? options.default : null);
  const buildKey = current ? buildHash(current) : "";

  // The story trace is pure data from the backend engine; it is played back
  // here, and the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let cancelled = false;
    const load =
      liveScenario === STORY_SCENARIO
        ? fetchAssemble().then((res) => ({
            trace: res.trace,
            viz: res.viz,
            intro: { title: res.introTitle, body: res.intro },
          }))
        : fetchPopulation(liveScenario).then((res) => ({
            trace: res.trace,
            viz: res.viz,
            intro: { title: res.scenario.name, body: res.scenario.summary },
          }));
    Promise.all([fetchAnatomy(), load])
      .then(([an, res]) => {
        if (cancelled) return;
        setError(null);
        setAnatomy(an);
        setTrace(res.trace);
        setTraceScenario(liveScenario);
        setViz(res.viz ?? null);
        setIntro(res.intro);
        if (appliedFor.current !== liveScenario) {
          // The tour drives the cursor itself.
          if (page !== "tour") {
            const s = initialStepFromHash(res.trace);
            setCursor(s ?? 0);
          }
          appliedFor.current = liveScenario;
        }
      })
      .catch((e) => !cancelled && setError(String(e)));
    return () => {
      cancelled = true;
    };
    // `page` only matters through liveScenario.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the story still plays
  }, [level]);

  // The reader's own build is judged separately from the story.
  useEffect(() => {
    if (!current) return;
    fetchVerdict(current)
      .then((v) => {
        setVerdict(v);
        setError(null);
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [buildKey]);

  const pickBuild = useCallback((b: BuildRequest) => {
    setPicked(b);
    window.history.replaceState(null, "", `#${buildHash(b)}`);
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

  const shown = trace[cursor] ?? null;
  const failing = traceScenario !== STORY_SCENARIO;
  const state = failing ? null : (shown as AssembleState | null);
  const failState = failing ? (shown as PopulationState | null) : null;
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

  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      window.history.replaceState(
        null,
        "",
        id === STORY_SCENARIO ? window.location.pathname + window.location.search : `#scenario=${id}`,
      );
      appliedFor.current = null;
      setScenario(id);
    },
    [stop],
  );

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const named = buildFromHash(window.location.hash);
      if (named) setPicked(named);
      const next = scenarioFromHash();
      if (pageFromHash() === "assemble") setScenario(next);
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
        <h1>Dell PowerEdge R7615</h1>
        <nav className="nav">
          <button
            className={page === "assemble" ? "active" : ""}
            onClick={() => setPage("assemble")}
          >
            Memory and GPUs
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
        {page === "assemble" && (
          <span className="sub">
            {shown ? `${shown.label} · t+${shown.elapsedSeconds}s` : "—"}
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
              // ServerView draws 105 x 57: the map plus margins and the strip.
              stageAspect={105 / 57}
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
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong>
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

      {page === "assemble" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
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
                  active={new Set(shown?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {failState && <DimmStrip failed={failState.failedDimm} fitted={failState.dimmsFitted} />}
              {shown && (
                <div className="poweron-desc">
                  <strong>{shown.label}.</strong> {shown.description}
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
              {failing && (
                <div className="mini an-hint">
                  {scenarios.find((s) => s.id === traceScenario)?.basis}
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts the step is about: the twelve
                DIMM slots, one per channel, sit above and below the processor
                {failing ? "" : "; risers R1 and R4 take the double-width GPUs"}.
                Click a block to pin what it is; the full tour lives under Guided
                tour.
              </div>
            </div>
            {!failing && verdict && <VerdictPanel verdict={verdict} />}
          </div>

          <aside className="controls">
            {scenarios.length > 1 && (
              <div className="an-panel">
                <label className="field">
                  Story
                  <select aria-label="Story" value={scenario} onChange={(e) => chooseScenario(e.target.value)}>
                    {scenarios.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            <div className="an-panel">
              <h2>Playback</h2>
              <div className="btnrow tw-controls-bar">
                {running ? (
                  <button className="primary" onClick={stop}>
                    Pause
                  </button>
                ) : (
                  <button className="primary" onClick={run}>
                    Run
                  </button>
                )}
                <button onClick={step}>Step</button>
                <button onClick={reset}>Reset</button>
              </div>
              <label className="field" style={{ marginTop: 10 }}>
                Speed
                <input type="range" min={1} max={20} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} />
              </label>
              <div className="phase">
                {done ? "✓ " : ""}
                {shown?.label ?? "—"}
              </div>
            </div>
            {failing ? (
              <PopulationCounters state={failState} stepIndex={cursor} stepCount={trace.length} />
            ) : (
              <AssembleCounters state={state} stepIndex={cursor} stepCount={trace.length} />
            )}
            {!failing && current && <BuildControls options={options} build={current} onBuild={pickBuild} />}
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
