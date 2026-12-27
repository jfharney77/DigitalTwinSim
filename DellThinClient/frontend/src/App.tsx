import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchScenarios, fetchSession, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { StackView } from "./components/StackView";
import { SessionControls } from "./components/SessionControls";
import { SessionCounters } from "./components/SessionCounters";
import { DropsPanel } from "./components/DropsPanel";
import { LatencyPanel } from "./components/LatencyPanel";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { CallPanel } from "./components/CallPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Explain, LatencyLabInputs } from "./types";
import type {
  CallTable,
  ScenarioId,
  ScenarioInfo,
  SessionState,
  StackAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "session" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "session";
}

const PAGE_HASH: Record<Page, string> = {
  session: "",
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

// The session page's hash: #step=N, #phase=<name>, #scenario=<id>, and any
// of them joined with "&". Other pages' hashes carry no "=" and parse to
// nothing here.
function hashParams(): URLSearchParams {
  const h = window.location.hash.slice(1);
  return new URLSearchParams(h.includes("=") ? h : "");
}

function scenarioFromHash(): ScenarioId {
  const want = hashParams().get("scenario");
  return want === "call-offloaded" || want === "call-not-offloaded"
    ? want
    : "session";
}

// #step=N / #phase=<name> start playback at a chosen step.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const step = hashParams().get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = hashParams().get("phase");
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
    const current = scenarioRef.current;
    const want =
      page === "session" && current !== "session"
        ? `scenario=${current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<StackAnatomy | null>(null);
  const [trace, setTrace] = useState<SessionState[]>([]);
  const [scenario, setScenario] = useState<ScenarioId>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [callTable, setCallTable] = useState<CallTable | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [configKb, setConfigKb] = useState(240);
  const [viz, setViz] = useState<Viz | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(6);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<SessionState[]>([]);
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
    // A slow answer for a scenario the reader has left must not land.
    let stale = false;
    Promise.all([fetchAnatomy(), fetchSession(scenario)])
      .then(([an, po]) => {
        if (stale) return;
        setCallTable(po.callTable ?? null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setConfigKb(po.deviceConfigKb);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, scenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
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

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the expensive step (the link drop) so its cost is
      // visible.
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

  // A new scenario starts from its first step, or from the one the hash names.
  const switchScenario = useCallback(
    (id: ScenarioId) => {
      if (id === scenarioRef.current) return;
      stop();
      scenarioRef.current = id;
      setScenario(id);
      setCursor(0);
      setTrace([]);
      hashApplied.current = false;
    },
    [stop],
  );

  // The tour narrates the recorded session, so its cursor indexes that trace.
  useEffect(() => {
    if (page === "tour") switchScenario("session");
  }, [page, switchScenario]);

  // The graded lab (#labs, #lab=<id>, DCI-289): the reader edits the reach
  // panel's inputs and the backend grades them. Held by id so a level
  // refetch re-levels the prose.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labInputs, setLabInputs] = useState<LatencyLabInputs | null>(null);
  useEffect(() => {
    Promise.all([fetchLabs(), fetchExplain()])
      .then(([ls, ex]) => {
        setLabs(ls);
        setExplains(ex);
      })
      .catch(() => setLabs([]));
  }, [level]);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? labs[0] ?? null;
  useEffect(() => {
    if (activeLab && labInputs === null) setLabInputs(activeLab.start);
  }, [activeLab, labInputs]);
  useEffect(() => {
    const onHash = () => {
      const h = labFromHash();
      setLabsOpen(h.open);
      if (h.id) setActiveLabId(h.id);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
  // Arriving at #labs or #lab=<id>: the panel sits under the reach panel,
  // so bring it into view once it has something to show.
  const labScrolled = useRef(false);
  useEffect(() => {
    if (!labsOpen) {
      labScrolled.current = false;
      return;
    }
    if (labScrolled.current || labs.length === 0) return;
    labScrolled.current = true;
    document.querySelector(".lab-panel")?.scrollIntoView();
  }, [labsOpen, labs]);

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const wanted = scenarioFromHash();
      if (pageFromHash() === "session" && wanted !== scenarioRef.current) {
        // The fetch for the new trace applies the step named in the hash.
        switchScenario(wanted);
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
  }, [stop, switchScenario]);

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
        <h1>Dell Thin Client</h1>
        <nav className="nav">
          <button
            className={page === "session" ? "active" : ""}
            onClick={() => setPage("session")}
          >
            A session’s life
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Desk, link, datacentre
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
        {page === "session" && (
          <span className="sub">
            {state
              ? `${state.label} · ${state.userDataOnDeviceMb.toFixed(1)} MB of user data on the device`
              : "—"}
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
              // StackView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the session page plays.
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
                    <p className="tour-trace">
                      Session trace: <strong>{state.label}</strong> · user
                      data on device {state.userDataOnDeviceMb.toFixed(1)} MB
                      · in the datacentre {state.sessionDataMb.toFixed(1)} MB
                      · files saved {state.filesSaved} · work paused{" "}
                      {state.workPausedSeconds} s (illustrative)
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

      {page === "session" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary session-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="session-lab-link"
              onClick={() => {
                window.location.hash = "#labs";
              }}
            >
              Graded lab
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
                  mediaPath={state?.mediaPath}
                />
              )}
              {state && (
                <div className="session-desc">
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
              {callTable && <CallPanel table={callTable} scenario={scenario} />}
              {/* The drop panel is about the recorded session's 40 s drop. */}
              {scenario === "session" && <DropsPanel />}
              {/* The reach panel splits the recorded session's 28 ms. */}
              {scenario === "session" && <LatencyPanel />}
              {scenario === "session" && labsOpen && (
                <LabPanel
                  labs={labs}
                  lab={activeLab}
                  scenario={labInputs}
                  explains={explains}
                  idleNote="A host that sends no frames has no delay to measure and passes nothing."
                  controls={labInputs && <LabControls inputs={labInputs} onChange={setLabInputs} />}
                  onSelect={(l) => {
                    setActiveLabId(l.id);
                    setLabInputs(l.start);
                    window.history.replaceState(null, "", `#lab=${l.id}`);
                  }}
                  onLoadStart={(l) => setLabInputs(l.start)}
                  onClose={() => {
                    window.location.hash = "";
                  }}
                />
              )}
              {scenario === "session" ? (
                <div className="mini an-hint">
                  Highlighted blocks are the parts doing work at this step.
                  Watch user data on device: it reads zero from power on to
                  power cut, while files saved and session data climb on the
                  right of the map, where the desktop runs. The arrows on the
                  narrow strip show what crosses the link, and they vanish
                  when it drops; that step is the cost of the design. Click a
                  block to pin what it is.
                </div>
              ) : (
                <div className="mini an-hint">
                  Highlighted blocks are the parts doing work at this step.
                  On the call step a second path shows where the camera and
                  the other person's picture travel: under the datacentre
                  when the call is offloaded, through it when it is not.
                  Click a block to pin what it is.
                </div>
              )}
            </div>
          </div>

          <aside className="controls">
            <div className="an-panel scenario-panel">
              <h2>Scenario</h2>
              <label className="field">
                What happens in the session
                <select
                  value={scenario}
                  onChange={(e) => {
                    const id = e.target.value as ScenarioId;
                    switchScenario(id);
                    window.location.hash =
                      id === "session" ? "" : `scenario=${id}`;
                  }}
                >
                  {scenarios.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </label>
              <p className="mini">
                {scenarios.find((s) => s.id === scenario)?.summary}
              </p>
            </div>
            <SessionControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              calling={scenario !== "session"}
            />
            <SessionCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              deviceConfigKb={configKb}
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
