import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchConstants,
  fetchConfigPresets,
  fetchExplain,
  fetchScenarios,
  fetchSpares,
  fetchWorkloadPresets,
  simulate,
} from "./api";
import { FanWallPanel, SiteAirPanel } from "./components/AirPanels";
import { BatteryStrip } from "./components/BatteryStrip";
import { BuildPanel } from "./components/BuildPanel";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { SparesPanel } from "./components/SparesPanel";
import { ThemeToggle } from "@twinsim/twin-ui";
import { StripCharts } from "./components/StripCharts";
import { ThermalChassisView } from "./components/ThermalChassisView";
import { fanStates } from "./fanWall";
import { fetchLabs, labFromHash } from "./labs";
import { withSiteAir } from "./siteAir";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ChassisMap,
  ConfigPreset,
  Environment,
  Explain,
  GuidedScenario,
  Scenario,
  ServerConfig,
  SimEvent,
  SimResponse,
  SparesPlan,
  SparesSite,
  Workload,
  WorkloadPreset,
} from "./types";

// The simulation is precomputed by the pure backend engine (the repo's
// scenario→trace pattern); this component owns only the playback clock
// and the scenario state. Any change re-requests the trace; interactive
// mid-run actions (fan kills, filter changes, voltage sags) become timed
// events at the current cursor.

const DEFAULT_CONFIG: ServerConfig = {
  platform: "xr8000", cpuTdpW: 205, thermalConfig: "standard",
  dimms: 8, driveType: "ssd", drives: 2, accelsSingleWide: 2,
  ioCardW: 100, psuCount: 1, psuCapacityW: 800, redundancy: "1+0",
  access: "front", accelsDoubleWide: 0, gpuModel: "a30", optics: "sfp",
  storageMedia: "e3s",
};
const DEFAULT_WORKLOAD: Workload = { cpuPct: 85, memPct: 50, storagePct: 10, accelPct: 60 };
const DEFAULT_ENV: Environment = {
  inletC: 25, altitudeM: 0, dust: "moderate", filterMonths: 0, vibration: "none",
};

// The spares planner's site (DCI-074); the backend's defaults.
const DEFAULT_SITE: SparesSite = { servers: 6, visitDays: 90, rollCost: 600, policy: "roll" };

const SPEEDS = [1, 10, 60];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: phoenix-rooftop, fargo-february,
// filter-nobody-changed, brownout, hdd-mistake, mountain-site,
// who-sets-the-ceiling, long-cable). Returns
// null when the hash names no scenario.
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

  const [anatomy, setAnatomy] = useState<ChassisMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [workloadPresets, setWorkloadPresets] = useState<WorkloadPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<ServerConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [environment, setEnvironment] = useState<Environment>(DEFAULT_ENV);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationS, setDurationS] = useState(900);
  // Runs open warmed up (settled at the opening load and ambient) unless the
  // reader unticks it; labs keep the from-ambient start they are graded on.
  const [warmStart, setWarmStart] = useState(true);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(1);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  // Graded labs (#labs, #lab=<id>): held by id so a level refetch re-levels.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? null;
  const activeScenario = scenarios.find((g) => g.id === activeScenarioId) ?? null;
  const setActiveScenario = (g: GuidedScenario | null) => {
    setActiveScenarioId(g ? g.id : null);
    // Leaving a guided scenario inside lab mode keeps the lab's deep link.
    const labHash = labFromHash();
    const rest = labHash.open ? (labHash.id ? `#lab=${labHash.id}` : "#labs") : "";
    writeHash(g ? `#scenario=${g.id}` : rest);
  };

  // Prose-bearing content refetches on level change.
  useEffect(() => {
    Promise.all([fetchScenarios(), fetchExplain()])
      .then(([sc, ex]) => {
        setScenarios(sc);
        setExplains(ex);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  // The chassis map follows the platform: the XR7620 has its own. Both maps
  // share one 100×46 canvas, so the view does not shift on the swap.
  const mapPlatform = config.platform === "xr7620" ? "xr7620" : "sled";
  useEffect(() => {
    fetchAnatomy(mapPlatform)
      .then(setAnatomy)
      .catch((e) => setError(String(e)));
  }, [level, mapPlatform]);

  // Two constants the chassis view scales against (served, not copied).
  const [fanLimits, setFanLimits] = useState({ foulingCapPct: 50 });
  useEffect(() => {
    fetchConstants()
      .then((c) => setFanLimits({ foulingCapPct: 100 * c.constants.fouling_cap.value }))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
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

  const scenario: Scenario = useMemo(
    () => ({ config, workload, environment, durationS, events, warmStart }),
    [config, workload, environment, durationS, events, warmStart],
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

  // The spares kit follows the build, the load and the site, not the run:
  // the planner reads the opening conditions and ignores events.
  const [site, setSite] = useState<SparesSite>(DEFAULT_SITE);
  const [sparesPlan, setSparesPlan] = useState<SparesPlan | null>(null);
  const [sparesError, setSparesError] = useState<string | null>(null);
  const sparesDebounce = useRef<number | null>(null);
  useEffect(() => {
    if (sparesDebounce.current !== null) clearTimeout(sparesDebounce.current);
    sparesDebounce.current = window.setTimeout(() => {
      fetchSpares({ config, workload, environment }, site)
        .then((p) => {
          setSparesPlan(p);
          setSparesError(null);
        })
        .catch((e) => setSparesError(String(e)));
    }, 300);
    return () => {
      if (sparesDebounce.current !== null) clearTimeout(sparesDebounce.current);
    };
  }, [config, workload, environment, site]);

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

  const fanCount = anatomy ? anatomy.regions.filter((r) => r.kind === "cooling").length : 4;

  // Dead fans at the current cursor, derived from the event list. A pulled
  // or blanked fan is still not turning.
  const deadFans = useMemo(() => {
    const dead = new Set<number>();
    fanStates(events, state?.t ?? 0, Math.max(fanCount, 8)).forEach((st, i) => {
      if (st !== "live") dead.add(i);
    });
    return dead;
  }, [events, state, fanCount]);

  const fanAction = useCallback(
    (action: SimEvent["action"], index: number) => {
      const t = state?.t ?? 0;
      setEvents((evs) => [...evs, { atS: t, action, index }]);
    },
    [state],
  );

  const toggleFan = useCallback(
    (index: number) => {
      const t = state?.t ?? 0;
      setEvents((evs) => [
        ...evs,
        {
          atS: t,
          action: deadFans.has(index) ? "restore-fan" : "kill-fan",
          index,
        },
      ]);
    },
    [state, deadFans],
  );

  const cleanFilterNow = useCallback(() => {
    const t = state?.t ?? 0;
    setEvents((evs) => [...evs, { atS: t, action: "clean-filter" }]);
  }, [state]);

  const sagNow = useCallback(() => {
    const t = state?.t ?? 0;
    setEvents((evs) => [
      ...evs,
      { atS: t, action: "voltage-sag", value: 65, seconds: 10 },
    ]);
  }, [state]);

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEnvironment(g.scenario.environment);
    setEvents(g.scenario.events);
    setDurationS(g.scenario.durationS);
    setWarmStart(g.scenario.warmStart ?? false);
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
    setWarmStart(lab.start.warmStart ?? false);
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

  // Restart: drop what the reader did during the run (clicked fans, filter
  // changes, sags) and play again from t=0. A guided scenario keeps its own
  // scripted events, so its heat wave or sag still arrives on the rerun, and
  // the sliders keep whatever the reader has set.
  const restartRun = () => {
    setEvents(activeScenario ? activeScenario.scenario.events : []);
    setCursor(0);
    setRunning(true);
  };

  // The filter slider is the state at t=0; a change-the-filter event during
  // the run overrides it from that moment on.
  const filterChangedAt = useMemo(() => {
    const t = state?.t ?? 0;
    const past = events.filter((e) => e.action === "clean-filter" && e.atS <= t);
    return past.length ? Math.max(...past.map((e) => e.atS)) : null;
  }, [events, state]);

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.t <= (state?.t ?? 0));

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>PowerEdge XR · Rugged Edge</h1>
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
            ? `t+${state.t}s · ${state.poweredOn ? "running" : "OFF"} · ${state.acPowerW.toFixed(0)} W ${config.feed === "dc48" ? "from the battery feed" : "wall"} · ${state.inletEffectiveC.toFixed(0)} °C outside`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        {/* The lead is the backend's leveled anatomy overview (the prose
            test_leveling.py guards), so the first paragraph on the page
            reads in the register the reader asked for. The hard-coded
            text below it is only the pre-fetch fallback. */}
        <h2>
          {level <= 2
            ? "A server built to live outside the data center"
            : "The R760's physics, on hostile ground"}
        </h2>
        {anatomy?.overview ? (
          <p>{anatomy.overview}</p>
        ) : (
          <p>
            The same causal chain every server lives by — load makes
            power, power makes heat, heat spins the fans — with the
            environment sliders unlocked to where the XR-series actually
            lives: −25 to 65 °C ambient, dust that fouls the filter over
            sim-months, vibration that taxes spinning drives, and a
            single-phase feed that browns out.
          </p>
        )}
        <p className="mini">
          {level <= 2
            ? "The temperature limits come from Dell's own documents. The dust and vibration rates are our estimates, and they say so wherever they appear. Spinning hard drives are here to be learned from: the real XR8000 and XR4000 take flash memory only. This is a physics model to think with, not a service manual."
            : "The rated envelopes (−5…55 °C standard, −20…65 °C on select extended configs) are Dell's documented numbers; the fouling and vibration rates are labeled estimates, and the spinning-drive option is a thought experiment — Dell's XR8000 and XR4000 take M.2 flash only. This is a physics companion to the repo's narrative twins, not a service manual."}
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
        {/* Left — build panel */}
        <div className="thermal-col">
          <BuildPanel
            config={config}
            presets={configPresets}
            validations={result?.validations ?? []}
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
              </div>
            )}
          </div>
        </div>

        {/* Center — chassis + charts + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <ThermalChassisView
                anatomy={anatomy}
                state={state}
                deadFans={deadFans}
                selected={regionId}
                onSelect={setRegionId}
                onToggleFan={toggleFan}
                onCleanFilter={cleanFilterNow}
                foulingCapPct={fanLimits.foulingCapPct}
              />
            )}
            <div className="mini map-legend">
              bar = fan watts; warm part = what the dust adds. The split is
              this model's estimate, not a measurement.
            </div>
            {state && result && <BatteryStrip state={state} summary={result.summary} />}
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
              <button
                onClick={restartRun}
                title="Play again from t=0. Clears what you did during the run; a guided scenario keeps its scripted events."
              >
                Restart run
              </button>
              <label className="mini warm-toggle" title="Warmed up: the sled has already settled at the opening load and ambient. Off: the run begins with every part at ambient temperature and the fans at their floor.">
                <input
                  type="checkbox"
                  checked={warmStart}
                  onChange={(e) => {
                    setWarmStart(e.target.checked);
                    setCursor(0);
                  }}
                />{" "}
                Start warmed up
              </label>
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
              twin="PhysicsXR"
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
            What we don't model: CFD, per-core DVFS, cold starts (Dell's
            guide sets 0 °C minimums for the CPU and memory and requires
            the Heater Manager option to start below +5 °C — the real
            reason for the lower rating), filter media chemistry, liquid water once it has
            condensed (the optional site-air model flags the dew point and estimates
            corrosion; its lifetimes are illustrative), and, on
            the −48 V battery feed, temperature, hysteresis and supply restart (its limits
            are estimates, and the sag button belongs to the AC line). PSU
            conversion loss vents outside the front-to-back path. The rated
            envelopes are Dell's documented numbers; most other constants
            are estimates — every one carries a source tag in the backend's
            constants table.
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
            {(
              [
                ["CPU", "cpuPct"],
                ["Memory", "memPct"],
                ["Storage", "storagePct"],
                [config.platform === "xr7620" ? "Accelerator / GPU" : "Accelerator", "accelPct"],
              ] as const
            ).map(([label, key]) => (
              <label key={key} className="field">
                {label} {workload[key]}%
                <input
                  type="range" min={0} max={100} value={workload[key]}
                  onChange={(e) =>
                    setWorkload({ ...workload, [key]: +e.target.value })
                  }
                />
              </label>
            ))}
          </div>
          <div className="an-panel">
            <h2>Environment — the unlocked sliders</h2>
            <label className="field">
              Ambient {environment.inletC} °C
              <input
                type="range" min={-25} max={65} value={environment.inletC}
                onChange={(e) =>
                  setEnvironment({ ...environment, inletC: +e.target.value })
                }
              />
              <span className="mini">
                Rated: −5…55 °C standard · −20…65 °C extended (select configs)
              </span>
            </label>
            <label className="field">
              Altitude {environment.altitudeM} m
              <input
                type="range" min={0} max={3000} step={100}
                value={environment.altitudeM}
                onChange={(e) =>
                  setEnvironment({ ...environment, altitudeM: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Site dust
              <select
                value={environment.dust}
                onChange={(e) =>
                  setEnvironment({
                    ...environment,
                    dust: e.target.value as Environment["dust"],
                  })
                }
              >
                <option value="clean">Clean (filtered indoor)</option>
                <option value="moderate">Moderate (roadside cabinet)</option>
                <option value="heavy">Heavy (desert rooftop, factory)</option>
              </select>
            </label>
            <label className="field">
              Months since filter service: {environment.filterMonths} at the
              start of the run
              {filterChangedAt !== null && (
                <span className="filter-changed">
                  {" "}· changed at t+{filterChangedAt}s, 0 since
                </span>
              )}
              <input
                type="range" min={0} max={24}
                value={environment.filterMonths}
                onChange={(e) =>
                  setEnvironment({
                    ...environment,
                    filterMonths: +e.target.value,
                  })
                }
              />
            </label>
            <label className="field">
              Vibration
              <select
                value={environment.vibration}
                onChange={(e) =>
                  setEnvironment({
                    ...environment,
                    vibration: e.target.value as Environment["vibration"],
                  })
                }
              >
                <option value="none">None (on a slab)</option>
                <option value="roadside">Roadside (traffic, wind)</option>
                <option value="vehicle">Vehicle (the rack is moving)</option>
              </select>
            </label>
            <label className="field air-model-toggle">
              <span>
                <input
                  type="checkbox"
                  checked={environment.airModel === "ideal-gas"}
                  onChange={(e) => {
                    const next = { ...environment };
                    if (e.target.checked) next.airModel = "ideal-gas";
                    else delete next.airModel;
                    setEnvironment(next);
                  }}
                />{" "}
                Air density from the site's pressure and the inlet's temperature
              </span>
            </label>
            <label className="field site-air-toggle">
              <span>
                <input
                  type="checkbox"
                  checked={environment.rhPct !== undefined}
                  onChange={(e) => setEnvironment(withSiteAir(environment, e.target.checked))}
                />{" "}
                Model the site's humidity and corrosive gases
              </span>
            </label>
            {environment.rhPct !== undefined && (
              <>
                <label className="field">
                  Relative humidity outside {environment.rhPct}%
                  <input
                    type="range" min={5} max={100} value={environment.rhPct}
                    onChange={(e) => setEnvironment({ ...environment, rhPct: +e.target.value })}
                  />
                  <span className="mini">ASHRAE's guideline asks for under 60%</span>
                </label>
                <label className="field">
                  Silver coupon {environment.silverRateAMonth ?? 150} Å/month
                  <input
                    type="range" min={0} max={3000} step={50}
                    value={environment.silverRateAMonth ?? 150}
                    onChange={(e) => setEnvironment({ ...environment, silverRateAMonth: +e.target.value })}
                  />
                </label>
                <label className="field">
                  Copper coupon {environment.copperRateAMonth ?? 250} Å/month
                  <input
                    type="range" min={0} max={3000} step={50}
                    value={environment.copperRateAMonth ?? 250}
                    onChange={(e) => setEnvironment({ ...environment, copperRateAMonth: +e.target.value })}
                  />
                </label>
                <label className="field">
                  Chemical filter removes {Math.round((environment.chemFilterEff ?? 0) * 100)}% of the gases
                  <input
                    type="range" min={0} max={95} step={5}
                    value={Math.round((environment.chemFilterEff ?? 0) * 100)}
                    onChange={(e) => setEnvironment({ ...environment, chemFilterEff: +e.target.value / 100 })}
                  />
                </label>
                <label className="field">
                  Powered {Math.round((environment.poweredFraction ?? 1) * 100)}% of the time
                  <input
                    type="range" min={0} max={100} step={5}
                    value={Math.round((environment.poweredFraction ?? 1) * 100)}
                    onChange={(e) => setEnvironment({ ...environment, poweredFraction: +e.target.value / 100 })}
                  />
                </label>
              </>
            )}
            <div className="btnrow">
              {config.feed !== "dc48" && (
                <button onClick={sagNow}>Sag the feed (65%, 10 s)</button>
              )}
              <button onClick={cleanFilterNow}>Change the filter now</button>
              <button
                onClick={() =>
                  setEvents((evs) => [
                    ...evs,
                    { atS: state?.t ?? 0, action: "kill-psu" },
                  ])
                }
              >
                Kill a PSU
              </button>
            </div>
          </div>
          <Instruments
            state={state}
            summary={result?.summary ?? null}
            fanCount={fanCount}
            explains={explains}
            explainOn={explainOn}
          />
          <FanWallPanel
            state={state}
            events={events}
            fanCount={fanCount}
            backflow={config.fanBackflow ?? "stopped"}
            onFanAction={fanAction}
            explain={explains.find((e) => e.id === "fan-network")}
            explainOn={explainOn}
          />
          <SiteAirPanel
            state={state}
            summary={result?.summary ?? null}
            explain={explains.find((e) => e.id === "site-air")}
            explainOn={explainOn}
          />
          <SparesPanel
            plan={sparesPlan}
            site={site}
            onSite={setSite}
            explain={explains.find((e) => e.id === "spares")}
            explainOn={explainOn}
            error={sparesError}
          />
          <StripCharts trace={trace} cursor={cursor} />
        </div>
      </div>
    </div>
  );
}
