import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  NO_RULE,
  WRONG_SCENARIO,
  fetchAnatomy,
  fetchDrive,
  fetchHoldCost,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { VehicleView } from "./components/VehicleView";
import { DriveControls } from "./components/DriveControls";
import { DriveCounters } from "./components/DriveCounters";
import { HoldCostTable } from "./components/HoldCostTable";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "./types";
import type { ArbitingRule, DriveState, HoldCostResponse, Stat, VehicleAnatomy } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "drive" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "drive";
}

const PAGE_HASH: Record<Page, string> = {
  drive: "",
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

// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
//   #scenario=silent-wrong-answer&rule=<id>
// All of them fall through pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario|rule)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [DEFAULT_SCENARIO, "both-computers-fault", WRONG_SCENARIO];
const RULE_IDS = [NO_RULE, "self-check", "plausibility", "third-voter"];

function ruleFromHash(): string {
  const r = hashParams().rule;
  return r && RULE_IDS.includes(r) ? r : NO_RULE;
}

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// The starting cursor a #step=/#phase= link names, or null when the hash
// names neither (or an unknown phase) and playback starts at 0.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase !== undefined) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [rule, setRule] = useState<string>(ruleFromHash);
  const [wrong, setWrong] = useState<{
    rule: string;
    rules: ArbitingRule[];
    laneMarginMm: number;
    laneEdgeMs: number;
    wrongAccelMmS2: number;
  } | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenarioInfo, setScenarioInfo] = useState<ScenarioInfo | null>(null);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in
    // the address bar.
    const want =
      page === "drive" && scenario !== DEFAULT_SCENARIO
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

  const [anatomy, setAnatomy] = useState<VehicleAnatomy | null>(null);
  const [trace, setTrace] = useState<DriveState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [counterfactuals, setCounterfactuals] = useState<Stat[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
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
  // A new scenario is a new trace, which starts from the hash's step
  // or from zero.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const ruleRef = useRef(rule);
  ruleRef.current = rule;
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<DriveState[]>([]);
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
    let stale = false;
    Promise.all([fetchAnatomy(), fetchDrive(liveScenario, rule)])
      .then(([an, po]) => {
        if (stale) return;
        setScenarioInfo(po.scenario ?? null);
        setWrong(
          po.rules
            ? {
                rule: po.rule!,
                rules: po.rules,
                laneMarginMm: po.laneMarginMm!,
                laneEdgeMs: po.laneEdgeMs!,
                wrongAccelMmS2: po.wrongAccelMmS2!,
              }
            : null,
        );
        traceRef.current = po.trace;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setCounterfactuals(po.counterfactuals);
        setIntro({ title: po.introTitle, body: po.intro });
        const key = `${liveScenario}/${rule}`;
        if (appliedFor.current !== key) {
          const s = initialStepFromHash(po.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(s ?? 0);
          } else if (s !== null) {
            setCursor(s);
          }
          appliedFor.current = key;
          loadedOnce.current = true;
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, liveScenario, rule, stop]);

  // The hold-cost table sits beside the default trace's fault and handover
  // steps. Without it the trace still plays.
  const [holdCost, setHoldCost] = useState<HoldCostResponse | null>(null);
  useEffect(() => {
    fetchHoldCost()
      .then(setHoldCost)
      .catch(() => setHoldCost(null));
  }, [level]);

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
    setRule(NO_RULE);
    setScenario(id);
  }, []);

  // A different arbiting rule is a different trace too.
  const chooseRule = useCallback((id: string) => {
    window.history.replaceState(
      null,
      "",
      `#scenario=${WRONG_SCENARIO}${id === NO_RULE ? "" : `&rule=${id}`}`,
    );
    appliedFor.current = null;
    setRule(id);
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

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the long stage (the minimal-risk manoeuvre) so its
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
      const next = pageFromHash();
      setPage(next);
      if (next !== "drive") return;
      const nextScenario = scenarioFromHash();
      const nextRule = ruleFromHash();
      if (nextScenario !== scenarioRef.current || nextRule !== ruleRef.current) {
        // A different trace: the fetch effect places the cursor once it
        // has the right steps to place it in.
        appliedFor.current = null;
        setScenario(nextScenario);
        setRule(nextRule);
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

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA DRIVE Hyperion</h1>
        <nav className="nav">
          <button
            className={page === "drive" ? "active" : ""}
            onClick={() => setPage("drive")}
          >
            One drive, one fault
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The architecture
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
        {page === "drive" && (
          <span className="sub">
            {state ? `${state.label} · t+${(state.elapsedMs / 1000).toFixed(2)} s` : "—"}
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
              // VehicleView draws 105 x 59: the map plus margins and labels.
              stageAspect={105 / 59}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the landing page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <VehicleView
                  anatomy={anatomy}
                  active={stage.lit}
                  failed={new Set(state?.failedRegions ?? [])}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  channelStates={state?.channelStates}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · t+
                      {(state.elapsedMs / 1000).toFixed(2)} s (illustrative) ·
                      safe controllers {state.safeControllers} / 2 · seconds
                      without a safe controller{" "}
                      {state.secondsWithoutASafeController} · single points of
                      failure {state.singlePointsOfFailure} · command hold{" "}
                      {state.handoverGapMs} ms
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

      {page === "drive" && (
        <>
          <div className="an-hero">
            <h2>{scenarioInfo ? scenarioInfo.name : (intro?.title ?? "")}</h2>
            <p>{scenarioInfo ? scenarioInfo.summary : (intro?.body ?? "")}</p>
            {scenarioInfo && (
              <p className="scenario-line">
                <strong>What fails.</strong> {scenarioInfo.whatFails}{" "}
                <strong>What still holds.</strong> {scenarioInfo.whatHolds}
              </p>
            )}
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
                <VehicleView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  failed={new Set(state?.failedRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  channelStates={state?.channelStates}
                  ledger={trace.length ? { trace, cursor: Math.min(cursor, trace.length - 1) } : undefined}
                  setAside={state?.disagreeMs !== undefined && state.authority === "vehicle"}
                  drift={
                    wrong && state?.disagreeMs !== undefined
                      ? {
                          state,
                          rule: wrong.rule,
                          detectMs: wrong.rules.find((r) => r.id === wrong.rule)!.detectMs,
                          laneMarginMm: wrong.laneMarginMm,
                          laneEdgeMs: wrong.laneEdgeMs,
                          accelMmS2: wrong.wrongAccelMmS2,
                        }
                      : undefined
                  }
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {holdCost &&
                scenario === DEFAULT_SCENARIO &&
                (state?.phase === "fault" || state?.phase === "handover") && (
                  <HoldCostTable cost={holdCost} />
                )}
              {scenarioInfo && (
                <div className="scenario-basis">
                  <p>
                    <strong>What is documented and what is this twin's reading.</strong>{" "}
                    {scenarioInfo.basis}
                  </p>
                  <div className="an-sources">
                    {scenarioInfo.sources.map((src) => (
                      <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
                        {src.label} ↗
                      </a>
                    ))}
                  </div>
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
                Highlighted blocks are the parts doing work during this
                stretch of the drive. Each lane is one control channel and
                carries its own state. A channel's command path lights only
                while that channel holds authority, so for most of the drive
                the lower path is dark although the lower computer is busy.
                {scenario === WRONG_SCENARIO
                  ? "A computer is drawn dashed in red only once a rule has named it; with no rule, neither ever is. The strip under the ledger shows how far the car has drifted towards the lane edge. Click"
                  : "When channel A faults, its computer is drawn dashed in red and the two counters at the top of the telemetry stay at zero. The command hold and the unused standby compute are the numbers that do not. Click"} a block to pin what it is;
                the full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <DriveControls
              scenarios={scenarios}
              scenarioId={scenario}
              onScenario={chooseScenario}
              rules={wrong?.rules}
              ruleId={rule}
              onRule={chooseRule}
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
            <DriveCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              counterfactuals={counterfactuals}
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
