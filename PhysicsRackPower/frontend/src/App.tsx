import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchConfigPresets,
  fetchExplain,
  fetchScenarios,
  simulate,
} from "./api";
import { ConfigPanel } from "./components/ConfigPanel";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { PhaseMeters } from "./components/PhaseMeters";
import { PlanPanel } from "./components/PlanPanel";
import { RackView } from "./components/RackView";
import { StripCharts } from "./components/StripCharts";
import { UpsPanel } from "./components/UpsPanel";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ConfigPreset,
  Environment,
  Explain,
  Feed,
  GuidedScenario,
  Phase,
  RackConfig,
  RackMap,
  Scenario,
  SimEvent,
  SimResponse,
} from "./types";

// The simulation is precomputed by the pure backend engine (the repo's
// scenario→trace pattern); this component owns only the playback clock
// and the scenario state. Any change re-requests the trace; interactive
// mid-run actions (utility failure, self-test) become timed events at
// the current cursor.

const DEFAULT_CONFIG: RackConfig = {
  loads: [
    { label: "Web 1", powerW: 300, phase: "A" },
    { label: "Web 2", powerW: 300, phase: "B" },
    { label: "DB 1", powerW: 400, phase: "C" },
    { label: "DB 2", powerW: 400, phase: "A" },
    { label: "App 1", powerW: 300, phase: "B" },
    { label: "App 2", powerW: 300, phase: "C" },
    { label: "Empty 7", powerW: 0, phase: "C" },
    { label: "Empty 8", powerW: 0, phase: "C" },
  ],
  breakerAmps: 16,
  upsChemistry: "vrla",
  upsNameplateWh: 2000,
  upsAgeYears: 1,
  startChargePct: 100,
};

const DEFAULT_ENV: Environment = { roomTempC: 25 };
const NEXT_PHASE: Record<Phase, Phase> = { A: "B", B: "C", C: "A" };
const SPEEDS = [1, 10, 60];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: balance-the-phases, old-batteries,
// self-test-truth, breaker-math, chemistry-choice, plan-the-moves,
// the-second-feed-is-not-spare). Returns null when
// the hash names no scenario.
function scenarioIdFromHash(): string | null {
  const m = window.location.hash.match(/#scenario=([a-z0-9_-]+)$/i);
  return m ? m[1] : null;
}

// Keep the address bar pointing at what is loaded without firing hashchange.
function writeHash(hash: string) {
  const url = window.location.pathname + window.location.search + hash;
  window.history.replaceState(null, "", url);
}

export function App() {
  useEffect(() => {
    document.body.classList.add("dell-body");
  }, []);

  const [anatomy, setAnatomy] = useState<RackMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<RackConfig>(DEFAULT_CONFIG);
  const [environment, setEnvironment] = useState<Environment>(DEFAULT_ENV);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationS, setDurationS] = useState(900);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(1);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  const activeScenario = scenarios.find((g) => g.id === activeScenarioId) ?? null;
  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const setActiveScenario = (g: GuidedScenario | null) => {
    setActiveScenarioId(g ? g.id : null);
    // Leaving a guided scenario inside lab mode keeps the lab's deep link.
    const labHash = labFromHash();
    const rest = labHash.open ? (labHash.id ? `#lab=${labHash.id}` : "#labs") : "";
    writeHash(g ? `#scenario=${g.id}` : rest);
  };

  // Prose-bearing content refetches on level change.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchScenarios(), fetchExplain()])
      .then(([an, sc, ex]) => {
        setAnatomy(an);
        setScenarios(sc);
        setExplains(ex);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchLabs().then(setLabs).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchConfigPresets()
      .then(setConfigPresets)
      .catch((e) => setError(String(e)));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, environment, durationS, events }),
    [config, environment, durationS, events],
  );

  // Debounced re-simulation on any scenario change.
  const debounce = useRef<number | null>(null);
  useEffect(() => {
    if (debounce.current !== null) clearTimeout(debounce.current);
    debounce.current = window.setTimeout(() => {
      simulate(scenario)
        .then((r) => {
          setResult(r);
          setCursor((c) => Math.min(c, r.trace.length - 1));
          setError(null);
        })
        .catch((e) => setError(String(e)));
    }, 250);
    return () => {
      if (debounce.current !== null) clearTimeout(debounce.current);
    };
  }, [scenario]);

  const trace = result?.trace ?? [];
  const state = trace[cursor] ?? null;

  // Playback clock: 500 ms real tick advances `speed / 2` sim seconds.
  useEffect(() => {
    if (!running || trace.length === 0) return;
    const id = window.setInterval(() => {
      setCursor((c) => Math.min(c + Math.max(1, Math.round(speed / 2)), trace.length - 1));
    }, 500);
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  // Current phase of each slot at the cursor, derived from config plus
  // any move-load events that have fired by now.
  const livePhases = useMemo(() => {
    const phases = config.loads.map((ld) => ld.phase);
    const t = state?.t ?? 0;
    for (const e of events) {
      if (e.atS <= t && e.action === "move-load" && e.index != null && e.phase) {
        phases[e.index] = e.phase;
      }
    }
    return phases;
  }, [config, events, state]);

  const liveWatts = useMemo(() => {
    const watts = config.loads.map((ld) => ld.powerW);
    const t = state?.t ?? 0;
    for (const e of events) {
      if (e.atS <= t && e.action === "set-load" && e.index != null && e.value != null) {
        watts[e.index] = e.value;
      }
    }
    return watts;
  }, [config, events, state]);

  // TI-046: which PDUs an event has failed by the cursor.
  const failedFeeds = useMemo(() => {
    const failed = new Set<Feed>();
    const t = state?.t ?? 0;
    for (const e of [...events].sort((a, b) => a.atS - b.atS)) {
      if (e.atS > t || !e.feed) continue;
      if (e.action === "fail-feed") failed.add(e.feed);
      if (e.action === "restore-feed") failed.delete(e.feed);
    }
    return [...failed];
  }, [events, state]);

  const addEvent = (ev: Omit<SimEvent, "atS">) => {
    setEvents((evs) => [...evs, { atS: state?.t ?? 0, ...ev }]);
  };

  const cycleLoad = (index: number) => {
    // Direct config edit: instant, re-simulates from t=0. The guided
    // scenarios show the same thing as timed move-load events.
    const loads = config.loads.map((ld, i) =>
      i === index ? { ...ld, phase: NEXT_PHASE[ld.phase] } : ld,
    );
    setConfig({ ...config, loads });
  };

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setEnvironment(g.scenario.environment);
    setEvents(g.scenario.events);
    setDurationS(g.scenario.durationS);
    setCursor(0);
    setRunning(true);
  }, []);

  // Apply a #scenario= deep link once the scenario list first arrives, and
  // follow the hash afterwards (a link typed into an open tab, back button).
  const hashApplied = useRef(false);
  useEffect(() => {
    if (hashApplied.current || scenarios.length === 0) return;
    hashApplied.current = true;
    const id = scenarioIdFromHash();
    const g = scenarios.find((x) => x.id === id);
    if (g) applyGuided(g);
  }, [scenarios, applyGuided]);
  useEffect(() => {
    const onHash = () => {
      const id = scenarioIdFromHash();
      const g = scenarios.find((x) => x.id === id);
      if (g) applyGuided(g);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [scenarios, applyGuided]);

  // Labs: load a lab's start scenario into the ordinary controls. The start
  // is the naive default — it does not pass — and everything after that is
  // the learner's own work with the same dials every other mode uses. The
  // start carries the lab's timed events (the outage, the surge).
  const loadLabStart = useCallback((lab: Lab) => {
    setActiveScenarioId(null);
    setConfig(lab.start.config);
    setEnvironment(lab.start.environment);
    setEvents(lab.start.events);
    setDurationS(lab.start.durationS);
    setCursor(0);
    setRunning(false);
  }, []);

  // A #run= link (twin-ui's shareLink) carries the whole request and the tick.
  // It is sent through this app's own simulate first, so the model accepts or
  // refuses it, and only then loaded with the setters a lab's start uses. It
  // never opens a lab: choosing a lab afterwards loads that lab's start.
  const shared = useSharedRun<Scenario>({
    scenario,
    ready: anatomy !== null,
    regionIds: anatomy?.regions.map((r) => r.id),
    validate: simulate,
    apply: (body, at) => {
      setLabsOpen(false);
      setActiveLabId(null);
      loadLabStart({ start: body } as Lab);
      if (at.t !== null) setCursor(at.t);
      setRegionId(at.sel);
    },
  });
  const selectLab = useCallback(
    (lab: Lab) => {
      setLabsOpen(true);
      setActiveLabId(lab.id);
      writeHash(`#lab=${lab.id}`);
      loadLabStart(lab);
    },
    [loadLabStart],
  );
  // Apply a #lab=<id> deep link once the labs arrive, and follow the hash.
  const labHashApplied = useRef(false);
  useEffect(() => {
    if (labHashApplied.current || labs.length === 0) return;
    labHashApplied.current = true;
    const lab = labs.find((l) => l.id === labFromHash().id);
    if (lab) loadLabStart(lab);
  }, [labs, loadLabStart]);
  useEffect(() => {
    const onHash = () => {
      const h = labFromHash();
      if (!h.open) return;
      setLabsOpen(true);
      setActiveLabId(h.id);
      const lab = labs.find((l) => l.id === h.id);
      if (lab) loadLabStart(lab);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [labs, loadLabStart]);

  const reset = () => {
    setEvents([]);
    setActiveScenario(null);
    setCursor(0);
    setRunning(true);
  };

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.t <= (state?.t ?? 0));

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>Rack PDU &amp; UPS</h1>
        <nav className="nav">
          <button
            className={explainOn ? "active" : ""}
            onClick={() => setExplainOn(!explainOn)}
          >
            Explain mode
          </button>
          <button
            className={labsOpen ? "active nav-labs" : "nav-labs"}
            onClick={() => {
              setLabsOpen(!labsOpen);
              writeHash(labsOpen ? "" : activeLabId ? `#lab=${activeLabId}` : "#labs");
            }}
          >
            Labs
          </button>
        </nav>
        <span className="sub">
          {state
            ? `t+${state.t}s · ${
                !state.rackPowered
                  ? "DARK"
                  : state.onBattery
                    ? "ON BATTERY"
                    : "on utility"
              } · ${state.pduInputW.toFixed(0)} W`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Three phases, one breaker rule, and a battery that fades</h2>
        {anatomy?.overview ? (
          <p className="overview-lead">{anatomy.overview}</p>
        ) : (
          <p>
            Eight servers share three power feeds, each behind its own
            breaker, with a battery-backed UPS (uninterruptible power
            supply) underneath.
          </p>
        )}
        <p>
          PDU stands for power distribution unit, the metered power strip
          the servers plug into. UPS stands for uninterruptible power
          supply, the battery unit beneath them. Wattages and timings are
          illustrative; every constant is sourced or marked as an estimate.
        </p>
      </div>

      {labsOpen && (
        <LabPanel
          labs={labs}
          lab={activeLab}
          scenario={scenario}
          explains={explains}
          onSelect={selectLab}
          onLoadStart={loadLabStart}
          onExplain={() => setExplainOn(true)}
          onClose={() => {
            setLabsOpen(false);
            writeHash("");
          }}
        />
      )}

      <div className="thermal-grid">
        {/* Left — build panel + guided scenarios */}
        <div className="thermal-col">
          <ConfigPanel
            allowSecondFeed={!labsOpen}
            config={config}
            presets={configPresets}
            validations={result?.validations ?? []}
            onChange={(c) => {
              setConfig(c);
              setActiveScenario(null);
            }}
            onPreset={(p) => {
              setConfig(p.config);
              setEvents([]);
              setActiveScenario(null);
            }}
          />
          <div className="an-panel">
            <h2>Guided scenarios</h2>
            <div className="scenario-list">
              {scenarios.map((g) => (
                <button
                  key={g.id}
                  className={activeScenario?.id === g.id ? "active" : ""}
                  onClick={() => applyGuided(g)}
                >
                  {g.title}
                </button>
              ))}
            </div>
            {activeScenario && (
              <div className="mini scenario-narration">
                {activeScenario.narration.map((p, i) => (
                  <p key={i}>{p}</p>
                ))}
                <p className="scenario-question">? {activeScenario.question}</p>
              </div>
            )}
          </div>
        </div>

        {/* Center — rack + playback + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <RackView
                anatomy={anatomy}
                state={state}
                phases={livePhases}
                labels={config.loads.map((ld) => ld.label)}
                watts={liveWatts}
                cords={config.secondFeed
                  ? config.loads.map((ld) => (ld.cords ?? 2) === 2 ? "A+B" : ld.feed ?? "A")
                  : undefined}
                selected={regionId}
                onSelect={setRegionId}
                onCycleLoad={cycleLoad}
              />
            )}
            <div className="btnrow playback-row">
              <button className="primary" onClick={() => setRunning(!running)}>
                {running ? "Pause" : "Run"}
              </button>
              {SPEEDS.map((s) => (
                <button
                  key={s}
                  className={speed === s ? "active" : ""}
                  onClick={() => setSpeed(s)}
                >
                  ×{s}
                </button>
              ))}
              <button onClick={reset}>Reset</button>
              <input
                type="range"
                min={0}
                max={Math.max(trace.length - 1, 0)}
                aria-label="Position in the trace"
                value={cursor}
                onChange={(e) => {
                  setRunning(false);
                  setCursor(+e.target.value);
                }}
                style={{ flex: 1 }}
              />
            </div>
            <RunTools
              twin="PhysicsRackPower"
              scenarioId={activeScenarioId}
              scenario={scenario}
              trace={trace}
              cursor={cursor}
              sel={regionId}
              level={level}
              notice={shared.notice}
            />
            {selectedRegion && (
              <div className="mini region-card">
                <strong>{selectedRegion.label}.</strong>{" "}
                {selectedRegion.description}
              </div>
            )}
          </div>
          <div className="an-panel">
            <h2>Event log</h2>
            <div className="event-log">
              {visibleLog.length === 0 && (
                <div className="mini">No events yet — provoke some.</div>
              )}
              {visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  t+{e.t}s — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            What we don't model: inrush and transfer-time gaps (the few milliseconds a
            line-interactive UPS takes to switch — APC quotes 6 ms typical,
            10 ms maximum), harmonics (including the triplen currents that
            add in the neutral), loads with different power factors, PDU
            metering electronics (~5 W),
            battery internal resistance under load, and depth-of-discharge
            limits. On a short circuit: a UPS inverter's own fault limit, the
            feed breaker's thermal release, let-through energy and any
            maker's selectivity table. Fade rates and trip curves are estimates — every
            constant carries a source tag in the backend's constants table.
          </div>
        </div>

        {/* Right — meters, UPS, environment, charts */}
        <div className="thermal-col">
          <PhaseMeters
            state={state}
            explains={explains}
            explainOn={explainOn}
            breakerAmps={config.breakerAmps}
            failedFeeds={failedFeeds}
            onFeed={(feed, fail) =>
              addEvent({ action: fail ? "fail-feed" : "restore-feed", feed })
            }
            coordination={result?.summary.coordination}
            loads={config.loads}
            onShort={(index) => addEvent({ action: "short", index })}
            restart={result?.summary.restart}
          />
          {/* The planner would answer the phase-balance lab, so it is
              hidden while the labs are open (DCI-069). */}
          {!labsOpen && (
            <PlanPanel
              scenario={scenario}
              t={state?.t ?? 0}
              onApply={(evs) => setEvents((old) => [...old, ...evs])}
            />
          )}
          <UpsPanel
            state={state}
            summary={result?.summary ?? null}
            trace={trace}
            cursor={cursor}
            nameplateWh={config.upsNameplateWh}
            explains={explains}
            explainOn={explainOn}
            onUtilityFail={() => addEvent({ action: "utility-fail" })}
            onUtilityRestore={() => addEvent({ action: "utility-restore" })}
            onSelfTest={() => addEvent({ action: "self-test" })}
          />
          <div className="an-panel">
            <h2>Environment</h2>
            <label className="field">
              Room temperature {environment.roomTempC} °C
              <input
                type="range" min={15} max={45} value={environment.roomTempC}
                onChange={(e) =>
                  setEnvironment({ roomTempC: +e.target.value })
                }
              />
              <span className="mini">
                Battery ratings assume 25 °C. VRLA ages ~2× per +10 °C.
              </span>
            </label>
          </div>
          <StripCharts trace={trace} cursor={cursor} />
        </div>
      </div>
    </div>
  );
}
