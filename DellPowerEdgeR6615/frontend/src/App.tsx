import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  STORY_SCENARIO,
  fetchAnatomy,
  fetchBoard,
  fetchContrast,
  fetchOptions,
  fetchPopulate,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { BoardControls, BoardPanel, PopulateCounters } from "./components/BoardPanel";
import { ThermalPanel } from "./components/ThermalPanel";
import { CeilingCurve } from "./components/CeilingCurve";
import { boardFromHash, boardHash } from "./boardHash";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BoardRequest,
  BoardVerdict,
  Contrast,
  Options,
  PopulateState,
  ScenarioInfo,
  ServerAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "populate" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "populate";
}

const PAGE_HASH: Record<Page, string> = {
  populate: "",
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

// #scenario=<id> picks one of the growth stories; #scenario=<id>&step=N or &phase=<name>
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
    // Coming back to the trace page keeps a chosen growth story in the URL.
    const want =
      page === "populate" && scenario !== STORY_SCENARIO ? `scenario=${scenario}` : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page, scenario]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<PopulateState[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  // The tour always narrates the story trace.
  const liveScenario = page === "tour" ? STORY_SCENARIO : scenario;
  // Which scenario the loaded trace belongs to, while another one loads.
  const [traceScenario, setTraceScenario] = useState<string>(STORY_SCENARIO);
  const [contrast, setContrast] = useState<Contrast | null>(null);
  const [options, setOptions] = useState<Options | null>(null);
  // The board picked on the page; null until options arrive or a hash names one.
  const [picked, setPicked] = useState<BoardRequest | null>(() => boardFromHash(window.location.hash));
  const [verdict, setVerdict] = useState<BoardVerdict | null>(null);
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
  const traceRef = useRef<PopulateState[]>([]);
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
    fetchContrast()
      .then(setContrast)
      .catch((e) => setError(String(e)));
  }, []);

  const current: BoardRequest | null = picked ?? (options ? options.default : null);
  const boardKey = current ? boardHash(current) : "";

  // The story trace is pure data from the backend engine; it is played back
  // here, and the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchAnatomy(), fetchPopulate(liveScenario)])
      .then(([an, res]) => {
        if (cancelled) return;
        setError(null);
        setAnatomy(an);
        setTrace(res.trace);
        setTraceScenario(liveScenario);
        setViz(res.viz ?? null);
        setIntro({ title: res.introTitle, body: res.intro });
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

  // The reader's own board is judged separately from the story.
  useEffect(() => {
    if (!current) return;
    fetchBoard(current)
      .then((v) => {
        setVerdict(v);
        setError(null);
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [boardKey]);

  const pickBoard = useCallback((b: BoardRequest) => {
    setPicked(b);
    window.history.replaceState(null, "", `#${boardHash(b)}`);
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
  const growing = traceScenario !== STORY_SCENARIO;
  const fitted = shown ? { dimms: shown.dimms, dimmGb: shown.dimmGb } : undefined;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the steps the engine marks as costly, so the
      // reader has time with them.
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
      const named = boardFromHash(window.location.hash);
      if (named) setPicked(named);
      const next = scenarioFromHash();
      if (pageFromHash() === "populate") setScenario(next);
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
        <h1>Dell PowerEdge R6615</h1>
        <nav className="nav">
          <button
            className={page === "populate" ? "active" : ""}
            onClick={() => setPage("populate")}
          >
            Fill the board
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
        {page === "populate" && (
          <span className="sub">
            {shown ? shown.label : "—"}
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
                  fitted={fitted}
                />
              )}
              aside={
                <>
                  {shown && (
                    <p className="tour-trace">
                      Trace: <strong>{shown.label}</strong>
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

      {page === "populate" && (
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
                  fitted={fitted}
                />
              )}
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
              <div className="mini an-hint">
                {scenarios.find((x) => x.id === traceScenario)?.basis}
              </div>
              <div className="mini an-hint">
                Each bar is one memory module, longer for a bigger one; a dashed
                slot is empty. Click a block to pin what it is.
              </div>
            </div>
            {contrast && (
              <CeilingCurve
                contrast={contrast}
                capacityGb={shown?.capacityGb ?? 0}
                full={shown?.balanced ?? false}
              />
            )}
            {verdict && <BoardPanel verdict={verdict} />}
            {current && <ThermalPanel board={current} onBoard={pickBoard} />}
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
            <PopulateCounters state={shown} stepIndex={cursor} stepCount={trace.length} growing={growing} />
            {current && <BoardControls options={options} board={current} onBoard={pickBoard} />}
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
