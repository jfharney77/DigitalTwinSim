import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchConfigPresets,
  fetchExplain,
  fetchNpsh,
  fetchScenarios,
  fetchWorkloadPresets,
  simulate,
} from "./api";
import { ControlPanel } from "./components/ControlPanel";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LeakBench } from "./components/LeakBench";
import { ManifoldPanel } from "./components/ManifoldPanel";
import { SuctionPanel } from "./components/SuctionPanel";
import { YearCard } from "./components/YearCard";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { LoopView } from "./components/LoopView";
import { TraceViz } from "@twinsim/twin-ui";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  EconomizerRequest,
  Manifold,
  Strainer,
  CduConfig,
  ConfigPreset,
  Environment,
  Explain,
  GuidedScenario,
  LoopMap,
  LoopPressure,
  NpshTables,
  Scenario,
  SimEvent,
  SimResponse,
  Workload,
  WorkloadPreset,
} from "./types";

// The simulation is precomputed by the pure backend engine (the repo's
// scenario→trace pattern); this component owns only the playback clock
// and the scenario state. Any change re-requests the trace; interactive
// mid-run actions (pump kills) become timed events at the current cursor.

const DEFAULT_CONFIG: CduConfig = {
  trayGroups: 5, pumps: 3, flowSetpointLpm: 340, minSupplyC: 32,
  policy: "coordinated", outagePolicy: "hold-target",
};
const DEFAULT_WORKLOAD: Workload = { utilPct: 100 };
const DEFAULT_ENV: Environment = {
  facilitySupplyC: 17, dewPointC: 12, facilityFlowPct: 100, hxFoulingPct: 0,
  facilityVolumeL: 0, tank: "mixed", ups: ["cdu_pumps", "facility_pumps"],
};

// Run lengths on offer once an outage is in play: a ride-through on stored
// water outlasts the default 15 minutes.
const RUN_LENGTHS = [900, 1800, 3600, 7200];

const SPEEDS = [1, 10, 60];

// The guided scenario whose fault is not named until the reader asks (TI-045).
const HIDDEN_FAULT_ID = "which-fault";
// Rules that would name it.
const FAULT_RULES = ["strainer", "hx-fouling"];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: size-the-cdu, warm-water-day, warm-water-panic,
// one-pump-down, no-spare, fouled-exchanger, humid-morning, chillers-stop,
// chillers-stop-pumps-dark, chillers-stop-flat-cap, which-fault). Returns null when the hash
// names no scenario.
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

  const [anatomy, setAnatomy] = useState<LoopMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [workloadPresets, setWorkloadPresets] = useState<WorkloadPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<CduConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [environment, setEnvironment] = useState<Environment>(DEFAULT_ENV);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationS, setDurationS] = useState(900);
  // Opt-in physics: absent from the request unless switched on, so the
  // default request stays the one a static build has prebaked.
  const [manifold, setManifold] = useState<Manifold | null>(null);
  const [economizer, setEconomizer] = useState<EconomizerRequest | null>(null);
  const [strainer, setStrainer] = useState<Strainer | null>(null);
  const [loopPressure, setLoopPressure] = useState<LoopPressure | null>(null);
  const [npshTables, setNpshTables] = useState<NpshTables | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [leakOpen, setLeakOpen] = useState(() => window.location.hash === "#leak");
  // Restart estimate carried by the next chiller-trip / utility-loss event.
  const [restartS, setRestartS] = useState(600);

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
    fetchLabs().then(setLabs).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    Promise.all([fetchConfigPresets(), fetchWorkloadPresets()])
      .then(([cp, wp]) => {
        setConfigPresets(cp);
        setWorkloadPresets(wp);
      })
      .catch((e) => setError(String(e)));
  }, []);

  // The suction tables are fetched when the reader first switches the
  // pressure model on, so a default page load asks for nothing new.
  const wantTables = loopPressure !== null && npshTables === null;
  useEffect(() => {
    if (!wantTables) return;
    fetchNpsh().then(setNpshTables).catch((e) => setError(String(e)));
  }, [wantTables]);

  const scenario: Scenario = useMemo(
    () => ({
      config, workload, environment, durationS, events,
      ...(manifold ? { manifold } : {}),
      ...(economizer ? { economizer } : {}),
      ...(strainer ? { strainer } : {}),
      ...(loopPressure ? { loopPressure } : {}),
    }),
    [config, workload, environment, durationS, events, manifold, economizer, strainer,
     loopPressure],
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
  }, [scenario, level]);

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

  // Dead pumps at the current cursor, derived from the event list.
  const deadPumps = useMemo(() => {
    const dead = new Set<number>();
    const t = state?.t ?? 0;
    for (const e of events) {
      if (e.atS <= t && e.index != null) {
        if (e.action === "fail-pump") dead.add(e.index);
        if (e.action === "restore-pump") dead.delete(e.index);
      }
    }
    return dead;
  }, [events, state]);

  const togglePump = useCallback(
    (index: number) => {
      const t = state?.t ?? 0;
      setEvents((evs) => [
        ...evs,
        {
          atS: t,
          action: deadPumps.has(index) ? "restore-pump" : "fail-pump",
          index,
        },
      ]);
    },
    [state, deadPumps],
  );

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEnvironment(g.scenario.environment);
    setEvents(g.scenario.events);
    setDurationS(g.scenario.durationS);
    setManifold(g.scenario.manifold ?? null);
    setStrainer(g.scenario.strainer ?? null);
    setLoopPressure(g.scenario.loopPressure ?? null);
    setRevealed(false);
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
  // the learner's own work with the same dials every other mode uses.
  const loadLabStart = useCallback((lab: Lab) => {
    setActiveScenarioId(null);
    setConfig(lab.start.config);
    setWorkload(lab.start.workload);
    setEnvironment(lab.start.environment);
    setEvents(lab.start.events);
    setDurationS(lab.start.durationS);
    setManifold((lab.start as Scenario).manifold ?? null);
    setEconomizer((lab.start as Scenario).economizer ?? null);
    setStrainer((lab.start as Scenario).strainer ?? null);
    setLoopPressure((lab.start as Scenario).loopPressure ?? null);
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

  const coldStart = () => {
    // Inside a lab the scripted disturbance (a facility flow loss, a pump failure)
    // is part of the problem, so Reset returns to the lab's events rather
    // than deleting them. The UI has no other way to rebuild a timed recovery.
    setEvents(labsOpen && activeLab ? activeLab.start.events : []);
    setActiveScenario(null);
    setCursor(0);
    setRunning(true);
  };

  const faultHidden = activeScenarioId === HIDDEN_FAULT_ID && !revealed;
  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.t <= (state?.t ?? 0));

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>PowerCool CDU · Loop Physics</h1>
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
          <button
            className={leakOpen ? "active nav-leak" : "nav-leak"}
            onClick={() => {
              setLeakOpen(!leakOpen);
              writeHash(leakOpen ? "" : "#leak");
            }}
          >
            Leak bench
          </button>
        </nav>
        <span className="sub">
          {state
            ? `t+${state.t}s · ${state.heatRemovedKw.toFixed(0)} kW moved · cap ${config.policy === "uncoordinated" ? "off" : `${state.capPct.toFixed(0)}%`}`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Facility water → heat exchanger → coolant → silicon → policy</h2>
        {/* The anatomy overview is authored at every reading level; the
            static text is only the fallback until it arrives. */}
        <p>
          {anatomy?.overview ??
            "A coolant distribution unit is a wall between two loops: " +
              "facility water on one side, the rack's coolant on the other, " +
              "and the Integrated Rack Controller deciding what gives when " +
              "the loop cannot keep up."}
        </p>
        <p>
          Companions: the DellIR7000 twin (this loop's commissioning story)
          and the DellPowerEdgeXE9712 twin (the trays making the heat). The
          physics is simplified on purpose; every constant is sourced or
          labeled an estimate.
        </p>
      </div>

      {leakOpen && (
        <LeakBench
          level={level}
          onClose={() => {
            setLeakOpen(false);
            writeHash("");
          }}
        />
      )}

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
          <ControlPanel
            config={config}
            presets={configPresets}
            validations={(result?.validations ?? []).filter(
              (v) => !(faultHidden && FAULT_RULES.includes(v.ruleId)),
            )}
            onChange={(c) => setConfig(c)}
            onPreset={(p) => {
              setConfig(p.config);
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
                {activeScenario.answer && activeScenario.id !== HIDDEN_FAULT_ID && (
                  <details className="scenario-answer" key={activeScenario.id}>
                    <summary>Show the answer</summary>
                    <p>{activeScenario.answer}</p>
                  </details>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Center — loop map + playback + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <LoopView
                anatomy={anatomy}
                state={state}
                start={trace[0] ?? null}
                deadPumps={deadPumps}
                installedPumps={config.pumps}
                facilityVolumeL={environment.facilityVolumeL}
                tank={environment.tank}
                selected={regionId}
                onSelect={setRegionId}
                onTogglePump={togglePump}
              />
            )}
            <div className="btnrow playback-row">
              <button
                className="primary"
                onClick={() => {
                  // Run from the last tick replays rather than doing nothing.
                  if (!running && cursor >= trace.length - 1) setCursor(0);
                  setRunning(!running);
                }}
              >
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
              <button onClick={coldStart}>Reset</button>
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
              twin="PhysicsCDU"
              scenarioId={activeScenarioId}
              scenario={scenario}
              trace={trace}
              cursor={cursor}
              sel={regionId}
              level={level}
              notice={shared.notice}
            />
            {activeScenario?.id === HIDDEN_FAULT_ID && (
              <div className="mini fault-prompt">
                <p>
                  <strong>Name the fault.</strong> Is it a clogging strainer, a
                  fouled exchanger or a failed pump? Run it and watch which
                  gauge moves first. The pressure gauges are assumed: no
                  C7000 pressure instrumentation is published.
                </p>
                {revealed ? (
                  <p className="fault-answer">{activeScenario.answer}</p>
                ) : (
                  <button className="fault-reveal" onClick={() => setRevealed(true)}>
                    Reveal the fault
                  </button>
                )}
              </div>
            )}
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
              {faultHidden && (
                <div className="mini">Held back until you reveal the fault.</div>
              )}
              {!faultHidden && visibleLog.length === 0 && (
                <div className="mini">No events yet — provoke some.</div>
              )}
              {!faultHidden && visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  t+{e.t}s — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            {level <= 2 ? (
              <>
                This is a simplified model. It leaves out several real
                effects, and nearly every number in it is an estimate rather
                than a measurement. The backend's constants table says which
                is which. The heat exchanger is tuned to leave about 3
                degrees between the building water and the rack's liquid at
                full load, inside what real units are rated at.
              </>
            ) : (
          <>
            What we don't model: temperature-dependent coolant properties in
            the exchanger, valve travel time (the facility valve here is an
            ideal controller), pump heat into the coolant, a fouling rate,
            glycol aging, water-side economizer dynamics, tray-level
            self-throttling (a tray bank here is either at full speed or
            tripped off, so the uncoordinated mode is a worst case; real
            trays slow their own clocks before a hard trip), leak events (the
            IRC's headline feature, a detection story rather than a
            thermodynamics one), and CFD (computational fluid dynamics)
            anywhere. The exchanger is a counterflow effectiveness-NTU model
            calibrated to an estimated 3 K approach at rated load; the
            derivation is in the app's MODEL.md.
            The C7000 and PowerRack were announced in May 2026 (the IRC in
            November 2025); press-release depth is what's public, so nearly every constant is an estimate and says
            so in the backend's table.
          </>
            )}
          </div>
        </div>

        {/* Right — workload, environment, instruments, charts */}
        <div className="thermal-col">
          <div className="an-panel">
            <h2>Workload</h2>
            <div className="btnrow">
              {workloadPresets.map((w) => (
                <button key={w.id} onClick={() => setWorkload(w.workload)}>
                  {w.name}
                </button>
              ))}
            </div>
            <label className="field">
              Utilization {workload.utilPct}%
              <input
                type="range" min={0} max={100} value={workload.utilPct}
                onChange={(e) => setWorkload({ utilPct: +e.target.value })}
              />
            </label>
          </div>
          <div className="an-panel">
            <h2>Environment</h2>
            <label className="field">
              Facility supply {environment.facilitySupplyC} °C at start
              {state && state.facSupplyC !== environment.facilitySupplyC
                ? ` · now ${state.facSupplyC.toFixed(0)} °C after a timed event`
                : ""}
              <input
                type="range" min={8} max={45} value={environment.facilitySupplyC}
                onChange={(e) =>
                  setEnvironment({ ...environment, facilitySupplyC: +e.target.value })
                }
              />
              <span className="mini">
                ASHRAE classes: W32 ≤32 °C · W40 ≤40 °C · W45 ≤45 °C. Dell states the C7000 accepts up to 40 °C.
              </span>
            </label>
            <label className="field">
              Room dew point {environment.dewPointC} °C at start
              {state && Math.abs(state.secSupplyC - state.dewMarginC - environment.dewPointC) > 0.05
                ? ` · now ${(state.secSupplyC - state.dewMarginC).toFixed(0)} °C after a timed event`
                : ""}
              <input
                type="range" min={2} max={28} value={environment.dewPointC}
                onChange={(e) =>
                  setEnvironment({ ...environment, dewPointC: +e.target.value })
                }
              />
              <span className="mini">
                {level <= 2
                  ? "Pipes colder than the dew point sweat, so the CDU keeps the coolant at least 2 degrees above it."
                  : "The CDU holds coolant supply ≥ dew point + 2 K."}
              </span>
            </label>
            <label className="field">
              Facility branch limit {environment.facilityFlowPct}% of design flow at start
              {state && state.facFlowCapPct !== environment.facilityFlowPct
                ? ` · now ${state.facFlowCapPct.toFixed(0)}% after a timed event`
                : ""}
              <input
                type="range" min={10} max={100} step={1} value={environment.facilityFlowPct}
                onChange={(e) =>
                  setEnvironment({ ...environment, facilityFlowPct: +e.target.value })
                }
              />
              <span className="mini">
                {level <= 2
                  ? "How much of the promised building water can actually arrive. Less than 100% is a shared pipe or a stuck valve."
                  : "The most water the facility branch can deliver; below 100% is a starved header or a stuck valve."}
              </span>
            </label>
            <label className="field">
              Exchanger fouling +{environment.hxFoulingPct}% at start
              {state && state.foulingPct !== environment.hxFoulingPct
                ? ` · now +${state.foulingPct.toFixed(0)}% after a timed event`
                : ""}
              <input
                type="range" min={0} max={400} step={10} value={environment.hxFoulingPct}
                onChange={(e) =>
                  setEnvironment({ ...environment, hxFoulingPct: +e.target.value })
                }
              />
              <span className="mini">
                {level <= 2
                  ? "Scale and slime on the plates, added to their clean resistance to heat. The amounts are made up for teaching."
                  : "Added to the clean plate resistance 1/UA₀. Illustrative levels, not a measured fouling rate."}
              </span>
            </label>
            <div className="btnrow env-events">
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    {
                      atS: state?.t ?? 0,
                      action: "set-facility-flow-cap",
                      value: 17,
                    },
                  ])
                }
              >
                Starve the facility branch (17%) now
              </button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    {
                      atS: state?.t ?? 0,
                      action: "set-facility-supply",
                      value: environment.facilitySupplyC + 6,
                    },
                  ])
                }
              >
                Warm-water event (+6 °C) now
              </button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "add-tray-group" },
                  ])
                }
              >
                Add a tray bank now
              </button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "set-strainer", value: 8 },
                  ])
                }
              >
                Clog the strainer (8×) now
              </button>
            </div>
            <label className="mini strainer-toggle">
              <input
                type="checkbox"
                checked={strainer != null}
                onChange={(e) => setStrainer(e.target.checked ? { multiplier: 1 } : null)}
              />{" "}
              {level <= 2
                ? "Show the pressure gauges (made up for teaching: the maker has not published any)"
                : "Show the CDU's pressure gauges (assumed instrumentation)"}
            </label>
          </div>
          <div className="an-panel outage-panel">
            <h2>When the chillers stop</h2>
            <label className="field">
              Facility water still circulating {(environment.facilityVolumeL / 1000).toFixed(2)} m³
              <input
                type="range" min={0} max={5000} step={250}
                value={environment.facilityVolumeL}
                onChange={(e) =>
                  setEnvironment({ ...environment, facilityVolumeL: +e.target.value })
                }
              />
              <span className="mini">
                {level <= 2
                  ? "The building water that keeps moving through this unit with the chillers off. Zero means the rack's own coolant is all there is."
                  : "This rack's share of the facility loop or buffer tank. 0 leaves the coolant loop's 815 kJ/K on its own."}
              </span>
            </label>
            <label className="field cfg-row">
              <span className="cfg-label">Tank</span>
              <select
                value={environment.tank}
                onChange={(e) =>
                  setEnvironment({ ...environment, tank: e.target.value as Environment["tank"] })
                }
              >
                <option value="mixed">Mixed (warms as one volume)</option>
                <option value="stratified">Stratified (cold water first)</option>
              </select>
            </label>
            <div className="field ups-row">
              <span>On the UPS</span>
              {(["cdu_pumps", "facility_pumps"] as const).map((load) => (
                <label key={load} className="ups-check">
                  <input
                    type="checkbox"
                    checked={environment.ups.includes(load)}
                    onChange={(e) =>
                      setEnvironment({
                        ...environment,
                        ups: e.target.checked
                          ? [...environment.ups, load]
                          : environment.ups.filter((u) => u !== load),
                      })
                    }
                  />
                  {load === "cdu_pumps" ? "CDU pumps" : "Facility pumps"}
                </label>
              ))}
            </div>
            <label className="field cfg-row">
              <span className="cfg-label">Outage policy</span>
              <select
                value={config.outagePolicy}
                onChange={(e) =>
                  setConfig({ ...config, outagePolicy: e.target.value as CduConfig["outagePolicy"] })
                }
              >
                <option value="hold-target">Hold target (cap when silicon is hot)</option>
                <option value="flat-cap">Flat cap (one cap, set at the outage)</option>
              </select>
            </label>
            <label className="field">
              Chillers expected back in {restartS} s
              <input
                type="range" min={60} max={1800} step={60} value={restartS}
                onChange={(e) => setRestartS(+e.target.value)}
              />
            </label>
            <label className="field cfg-row">
              <span className="cfg-label">Run length</span>
              <select value={durationS} onChange={(e) => setDurationS(+e.target.value)}>
                {[...new Set([...RUN_LENGTHS, durationS])].sort((a, b) => a - b).map((d) => (
                  <option key={d} value={d}>{Math.round(d / 60)} min</option>
                ))}
              </select>
            </label>
            <div className="btnrow outage-events">
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "chiller-trip", value: restartS },
                  ])
                }
              >
                Chillers stop now
              </button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "utility-loss", value: restartS },
                  ])
                }
              >
                Utility loss now
              </button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "chiller-restore" },
                  ])
                }
              >
                Chillers back now
              </button>
            </div>
            <span className="mini">
              {level <= 2
                ? "A chiller stop leaves every pump running. A utility loss also stops any pump that is not ticked above. Times are for this model's estimated loop, not a real hall."
                : "A chiller trip stops only the chillers; a utility loss also stops pumps not on the UPS. Times are for this twin's estimated loop volume and resistances, not design figures."}
            </span>
          </div>
          <ManifoldPanel
            manifold={manifold}
            state={state}
            level={level}
            onChange={setManifold}
            onEvent={(e) => setEvents((evs) => [...evs, e])}
          />
          <SuctionPanel
            loopPressure={loopPressure}
            state={state}
            level={level}
            tables={npshTables}
            explains={explains}
            explainOn={explainOn}
            onChange={setLoopPressure}
            onEvent={(e) => setEvents((evs) => [...evs, e])}
          />
          <YearCard
            request={economizer}
            year={result?.summary.economizer}
            level={level}
            onChange={setEconomizer}
          />
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            policy={config.policy}
            level={level}
          />
          <div className="an-panel">
            <h2>Strip charts — shared time axis</h2>
            <TraceViz
              viz={result?.viz}
              trace={trace}
              cursor={cursor}
              reveal="cursor"
              timeline={false}
              onCursor={(i) => {
                setRunning(false);
                setCursor(i);
              }}
            />
            <div className="mini">
              The whole run so far, from t+0 to the cursor. Watch the order
              after any change: the facility valve first, coolant supply
              behind it once the valve is wide open, silicon behind that,
              and the IRC cap last. The controller follows the sensors.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
