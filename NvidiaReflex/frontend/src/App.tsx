import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { DEFAULT_SCENARIO, SCENARIO_IDS, fetchAnatomy, fetchClick, fetchLedger, fetchScenarios, fetchTour } from "./api";
import { DEFAULT_MONITOR, DEFAULT_MOUSE_RATE_HZ, MOUSE_RATES_HZ, scanoutCaption } from "./ledgerQuery";
import { MonitorPanel } from "./components/MonitorPanel";
import type { LedgerResponse } from "./types";
import { AnatomyPage, KIND_LABEL, KIND_SWATCH } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PipelineView } from "./components/PipelineView";
import { ClickControls } from "./components/ClickControls";
import { ClickCounters } from "./components/ClickCounters";
import { JitterPanel } from "./components/JitterPanel";
import { CeilingPanel } from "./components/CeilingPanel";
import { ClickClockStrip } from "./components/ClickClockStrip";
import { lanesFor } from "./clockStrip";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "./types";
import type { CeilingStudy, ClickState, JitterStudy, PipelineAnatomy, ModeRow, RegionKind } from "./types";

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

// Deep links on the trace page, alone or joined with "&":
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

// #monitor=<id> opens the click page with that monitor chosen.
function monitorFromHash(): string {
  const m = window.location.hash.match(/^#monitor=([a-z0-9-]+)$/i);
  return m ? m[1] : DEFAULT_MONITOR;
}

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// Where playback starts: both fall through pageFromHash() and land on the
// default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParams();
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
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenarioInfo, setScenarioInfo] = useState<ScenarioInfo | null>(null);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in the
    // address, so the link can be shared.
    const want =
      page === "day" && scenario !== DEFAULT_SCENARIO
        ? `scenario=${scenario}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  const [anatomy, setAnatomy] = useState<PipelineAnatomy | null>(null);
  const [trace, setTrace] = useState<ClickState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [modes, setModes] = useState<ModeRow[]>([]);
  const [jitter, setJitter] = useState<JitterStudy | null>(null);
  const [ceiling, setCeiling] = useState<CeilingStudy | null>(null);
  // The monitor and mouse what-if: a second, small request beside the trace.
  const [monitor, setMonitor] = useState<string>(monitorFromHash);
  const [mouseRate, setMouseRate] = useState<number>(DEFAULT_MOUSE_RATE_HZ);
  const [ledger, setLedger] = useState<LedgerResponse | null>(null);
  // The mode-table row on the clock strip; none means the trace's own.
  const [modeId, setModeId] = useState<string | null>(null);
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
  // Apply the #step=/#phase= deep link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace
  // and starts from its own first step. The tour and every other page read
  // the happy path.
  const appliedFor = useRef<string | null>(null);
  const liveScenario = page === "day" ? scenario : DEFAULT_SCENARIO;

  useEffect(() => {
    if (page !== "day") return;
    fetchLedger(monitor, mouseRate)
      .then(setLedger)
      .catch((e) => setError(String(e)));
  }, [level, monitor, mouseRate, page]);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<ClickState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchClick(liveScenario)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setModes(po.modes);
        setJitter(po.jitter ?? null);
        setCeiling(po.ceiling ?? null);
        setScenarioInfo(po.scenario ?? null);
        if (appliedFor.current !== liveScenario) {
          const first = appliedFor.current === null;
          appliedFor.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the happy path still plays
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
      // Linger on each stage in proportion to its milliseconds (the GPU
      // render is the longest).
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
      const nextScenario = scenarioFromHash();
      if (nextScenario !== scenarioRef.current) {
        // A new trace: the fetch effect places the cursor when it arrives.
        stop();
        setScenario(nextScenario);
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

  // The picker: a new scenario is a new trace, so playback stops and the
  // address changes to a link that reopens it.
  const chooseScenario = (id: string) => {
    stop();
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO
        ? window.location.pathname + window.location.search
        : `#scenario=${id}`,
    );
    setScenario(id);
  };
  const failing = page === "day" ? scenarioInfo : null;

  // A new scenario drops the chosen row: the strip follows the trace again.
  useEffect(() => setModeId(null), [scenario]);
  const lanes = lanesFor(
    modes,
    modeId,
    scenario === "cpu-bound" ? "cpu-bound" : scenario === "refresh-ceiling" ? "display-bound" : "gpu-bound",
  );
  // Under a display ceiling a third lane, V-SYNC off, sits below the pair.
  const tearing = modes.find((m) => m.id === "ceiling-vsync-off");
  // The stages the trace has reached: the phases are named for them.
  const reached = new Set<string>(trace.slice(0, cursor + 1).map((s) => s.phase));

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const kinds = anatomy
    ? ([...new Set(anatomy.regions.map((r) => r.kind))] as RegionKind[])
    : [];

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA Reflex</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One click
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The pipeline
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Settings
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
            {state ? `${state.label} · click age ${state.clickAgeMs} ms` : "—"}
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
              // PipelineView draws 105 x 63: the map plus margins and labels.
              stageAspect={105 / 63}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the click page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PipelineView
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
                      Click trace: <strong>{state.label}</strong> · click age{" "}
                      {state.clickAgeMs} ms (Reflex off {state.cfClickAgeMs} ms) ·
                      in render queue {state.msWaitingInRenderQueue} ms (Reflex
                      off {state.cfMsWaitingInRenderQueue} ms) ·{" "}
                      {Number.isInteger(state.framesPerSecond) ? state.framesPerSecond : state.framesPerSecond.toFixed(1)} fps in both (timings illustrative; ages read off one clock, not added)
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
            <h2>{failing ? failing.name : (intro?.title ?? "")}</h2>
            <p>{failing ? failing.summary : (intro?.body ?? "")}</p>
            {failing && (
              <p className="scenario-basis">{failing.basis}</p>
            )}
            {scenarios.length > 1 && (
              <label className="field scenario-pick">
                Scenario
                <select
                  value={scenario}
                  onChange={(event) => chooseScenario(event.target.value)}
                >
                  {scenarios.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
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
              {anatomy && (
                <PipelineView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  scanoutCaption={scanoutCaption(ledger?.monitor ?? null)}
                />
              )}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {lanes && state && (
                <ClickClockStrip
                  lanes={lanes}
                  extra={tearing && lanes[0].id !== tearing.id ? tearing : undefined}
                  rows={modes}
                  reached={reached}
                />
              )}
              {jitter && <JitterPanel study={jitter} />}
              {ceiling && <CeilingPanel study={ceiling} />}
              {ledger && <MonitorPanel ledger={ledger} />}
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
                Highlighted blocks are the stages the click is in at this
                step, and a connector is drawn solid once both of its ends
                are lit. The thin dashed block in front of the GPU is the
                render queue: with Reflex on it is never lit, and at the
                hand-off the link runs from the driver straight to the GPU.
                The pacer above the input buffer is where Reflex holds the
                CPU, before the click is sampled. Click a block to pin what
                it is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ClickControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              monitors={ledger?.monitors}
              monitor={monitor}
              onMonitor={setMonitor}
              mouseRates={MOUSE_RATES_HZ}
              mouseRate={mouseRate}
              onMouseRate={setMouseRate}
            />
            <ClickCounters
              chosen={modeId}
              onChoose={setModeId}
              viz={viz}
              state={state}
              trace={trace}
              stepIndex={cursor}
              modes={modes}
            />
            {selectedRegion && (
              <section className="an-panel">
                <h2>{selectedRegion.label}</h2>
                <p className="an-desc">{selectedRegion.description}</p>
              </section>
            )}
            {anatomy && (
              <section className="legend an-panel">
                <h2>Stages</h2>
                {kinds.map((k) => (
                  <span key={k}>
                    <i
                      style={{
                        background: KIND_SWATCH[k],
                        border: "1px solid var(--sm-edge)",
                      }}
                    />
                    {KIND_LABEL[k]}
                  </span>
                ))}
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
