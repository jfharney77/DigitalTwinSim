import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  fetchAnatomy,
  fetchDataPath,
  fetchScenarios,
  fetchSlowPath,
  fetchTenant,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DpuView } from "./components/DpuView";
import { attemptsSoFar } from "./attemptGlyphs";
import { TenantControls } from "./components/TenantControls";
import { TenantCounters } from "./components/TenantCounters";
import { LevelControl } from "./components/LevelControl";
import { SlowPathPanel } from "./components/SlowPathPanel";
import { DataPathPanel } from "./components/DataPathPanel";
import { defaultChoice, hostCoresCell, pick } from "./dataPathText";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  DataPathChoice,
  DataPathData,
  DpuAnatomy,
  ModeRow,
  Scenario,
  SlowPathData,
  TenantState,
} from "./types";
import { FlowLayer, FlowLegend, Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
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

const HEALTHY = "healthy";

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> picks the trace. They compose with "&" in any order
// (#scenario=left-in-dpu-mode&phase=compromise). All of them fall through
// pageFromHash() and land on the default page.
function simHash(): { scenario: string; step: number | null; phase: string | null } {
  const out = { scenario: HEALTHY, step: null as number | null, phase: null as string | null };
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(scenario|step|phase)=([a-z0-9_-]+)$/i);
    if (!m) continue;
    if (m[1] === "scenario") out.scenario = m[2];
    else if (m[1] === "step" && /^\d+$/.test(m[2])) out.step = Number(m[2]);
    else if (m[1] === "phase") out.phase = m[2];
  }
  return out;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = simHash();
  if (step !== null) return Math.min(step, states.length - 1);
  if (phase !== null) {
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

  const [anatomy, setAnatomy] = useState<DpuAnatomy | null>(null);
  const [trace, setTrace] = useState<TenantState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [modes, setModes] = useState<ModeRow[]>([]);
  const [armTotal, setArmTotal] = useState(16);
  const [slowPath, setSlowPath] = useState<SlowPathData | null>(null);
  // The data-path what-if (DCI-400). The choice lives here because the mode
  // table in the side column shows the same position as the panel.
  const [dataPath, setDataPath] = useState<DataPathData | null>(null);
  const [dataPathChoice, setDataPathChoice] = useState<DataPathChoice | null>(null);
  // Which trace is playing: the happy path or the failure scenario. The hash
  // is the source of truth (the picker only rewrites it), so a scenario is
  // always a link somebody can share.
  const [scenario, setScenario] = useState<string>(() => simHash().scenario);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<TenantState[]>([]);
  traceRef.current = trace;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;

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
    Promise.all([fetchAnatomy(), fetchTenant(scenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        setAnatomy(an);
        setScenarios(sc);
        setError(null);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setModes(po.modes);
        setArmTotal(po.dpuArmCores);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        // A scenario id the backend does not know (a mistyped deep link):
        // say so and fall back to the happy path.
        if (scenario !== HEALTHY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${scenario}". Showing the restricted card.`);
          setScenario(HEALTHY);
          return;
        }
        setError(String(e));
      });
  }, [level, scenario]);

  // The slow-path planner does not depend on the scenario.
  useEffect(() => {
    fetchSlowPath()
      .then(setSlowPath)
      .catch((e) => setError(String(e)));
  }, [level]);

  // Nor does the data-path what-if. A level change refetches the prose and
  // keeps the position the reader chose: the numbers are the same at every level.
  useEffect(() => {
    fetchDataPath()
      .then((d) => {
        setDataPath(d);
        setDataPathChoice((c) => c ?? defaultChoice(d));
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

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the longest stage (the power cycle that applies the restriction).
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
      const wanted = simHash().scenario;
      if (pageFromHash() === "day" && wanted !== scenarioRef.current) {
        // A scenario change resets the cursor and lets the fetch effect
        // apply any #step=/#phase= once the new trace has arrived.
        stop();
        setNotice(null);
        setCursor(0);
        hashApplied.current = false;
        setScenario(wanted);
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

  // The guided tour narrates the happy path only.
  useEffect(() => {
    if (page === "tour" && scenario !== HEALTHY) {
      stop();
      setCursor(0);
      setScenario(HEALTHY);
    }
  }, [page, scenario, stop]);

  const pickScenario = useCallback(
    (id: string) => {
      stop();
      window.location.hash = id === HEALTHY ? "" : `scenario=${id}`;
      if (id === HEALTHY) {
        // An emptied hash may not fire hashchange in every browser.
        setNotice(null);
        setCursor(0);
        setScenario(HEALTHY);
      }
    },
    [stop],
  );
  const activeScenario = scenarios.find((s) => s.id === scenario) ?? null;
  const failing = scenario !== HEALTHY;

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
        <h1>NVIDIA BlueField-3 DPU</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One tenant
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Host and DPU
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Modes &amp; options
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
        {page === "day" && (
          <span className="sub">
            {state
              ? `${state.label} · policy changes from the host ${state.policyChangesFromHost}`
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
              // DpuView draws 105 x 67: the map plus margins and labels.
              stageAspect={105 / 67}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the tenant page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <DpuView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  tasks={state?.tasks}
                  hostile={state?.hostHostile}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Tenant trace: <strong>{state.label}</strong> · host cores
                      spent on infrastructure{" "}
                      {state.hostCoresSpentOnInfrastructure} · attempts from the
                      host {state.hostAttemptsTotal} · policy changes from the
                      host {state.policyChangesFromHost} · policy version{" "}
                      {state.policyVersion} · DPU Arm cores busy{" "}
                      {state.dpuArmCoresBusy} of 16 (task core counts
                      illustrative)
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

      {page === "day" && (
        <>
          <div className="an-hero">
            <h2>{failing && activeScenario ? activeScenario.name : (intro?.title ?? "")}</h2>
            <p>{failing && activeScenario?.intro ? activeScenario.intro : (intro?.body ?? "")}</p>
            <button
              className="primary day-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {notice && <div className="mini an-error scenario-notice">{notice}</div>}
              {anatomy && (
                <DpuView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  tasks={state?.tasks}
                  hostile={state?.hostHostile}
                  attempts={attemptsSoFar(trace, cursor)}
                  armBusy={state?.dpuArmCoresBusy}
                  armTotal={armTotal}
                  slowPath={state ?? undefined}
                  level={level}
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
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {slowPath &&
                (state?.phase === "firstpacket" || state?.phase === "fastpath") && (
                  <SlowPathPanel data={slowPath} />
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
              {dataPath && dataPathChoice && (
                <DataPathPanel
                  data={dataPath}
                  choice={dataPathChoice}
                  onChoice={setDataPathChoice}
                />
              )}
              {failing && activeScenario && (
                <div className="mini an-hint scenario-reading">
                  <p>{activeScenario.reading}</p>
                  {activeScenario.sources.length > 0 && (
                    <p>
                      Sources:{" "}
                      {activeScenario.sources.map((src, i) => (
                        <span key={src.url}>
                          {i > 0 ? "; " : ""}
                          <a href={src.url} target="_blank" rel="noreferrer">
                            {src.label}
                          </a>
                        </span>
                      ))}
                    </p>
                  )}
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step, and
                a connector is drawn solid once both of its ends are. The
                small pills inside a block are the infrastructure tasks that
                run there: green for software that occupies processor cores,
                amber for work the packet hardware does with none. Watch the
                pills: every one of them stays right of the thin PCIe link.
                Watch the bottom right too: the operator reaches the card
                through its own port, and that path never lights a block on
                the left. From the compromise on, each red arrow is one thing
                the host tried: a bar marks where it stopped. The cells in
                the Arm block are the card's busy cores, and the bar on the
                pipeline is the share of packets those cores ever saw. Click
                a block to pin what it is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <TenantControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              scenarios={scenarios}
              scenario={scenario}
              onScenario={pickScenario}
            />
            <TenantCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              regionLabel={(id) =>
                anatomy?.regions.find((r) => r.id === id)?.label ?? id
              }
              modes={modes}
              failing={failing}
              whatIf={
                dataPath && dataPathChoice
                  ? hostCoresCell(pick(dataPath, dataPathChoice).point, dataPath.hostCores)
                  : undefined
              }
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
