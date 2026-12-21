import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchConfigPresets,
  fetchExplain,
  fetchScenarios,
  fetchWorkloadPresets,
  simulate,
} from "./api";
import { ArrayView } from "./components/ArrayView";
import { BuildPanel } from "./components/BuildPanel";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { StripCharts } from "./components/StripCharts";
import { fetchLabs, labFromHash } from "./labs";
import { DriveModelPanel } from "./components/DriveModelPanel";
import { isDriveModelHash } from "./driveModel";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ArrayConfig,
  ArrayMap,
  ConfigPreset,
  Explain,
  GuidedScenario,
  Scenario,
  SimEvent,
  SimResponse,
  Workload,
  WorkloadPreset,
} from "./types";

// The simulation is precomputed by the pure backend engine (the repo's
// scenario→trace pattern); this component owns only the playback clock
// and the scenario state. Any change re-requests the trace; interactive
// mid-run actions (drive/controller failures) become timed events at the
// current cursor.

const DEFAULT_CONFIG: ArrayConfig = {
  model: "ME5024", driveType: "hdd-10k", driveCount: 24, driveTb: 2,
  raidLevel: "6", spares: 1, controllers: 2, hostInterface: "iSCSI",
};
const DEFAULT_WORKLOAD: Workload = { offeredKiops: 3, readPct: 70, blockKb: 8 };

const SPEEDS = [1, 10, 60];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: write-penalty, rebuild-20tb, second-failure,
// controller-failover, flash-ceiling). Returns null when the hash names no
// scenario.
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

  const [anatomy, setAnatomy] = useState<ArrayMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [workloadPresets, setWorkloadPresets] = useState<WorkloadPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch re-resolves the narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<ArrayConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationMin, setDurationMin] = useState(720);
  const [tickMinutes, setTickMinutes] = useState(1);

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
  // The drive model (#drive-model): its own panel, nothing to do with the run.
  const [driveModelOpen, setDriveModelOpen] = useState(() => isDriveModelHash(window.location.hash));
  useEffect(() => {
    const onHash = () => setDriveModelOpen(isDriveModelHash(window.location.hash));
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);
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
    Promise.all([fetchConfigPresets(), fetchWorkloadPresets()])
      .then(([cp, wp]) => {
        setConfigPresets(cp);
        setWorkloadPresets(wp);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, workload, durationMin, tickMinutes, events }),
    [config, workload, durationMin, tickMinutes, events],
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

  // Playback clock: 500 ms real tick advances `speed / 2` trace steps.
  useEffect(() => {
    if (!running || trace.length === 0) return;
    const id = window.setInterval(() => {
      setCursor((c) => Math.min(c + Math.max(1, Math.round(speed / 2)), trace.length - 1));
    }, 500);
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  const driveClick = useCallback(
    (index: number) => {
      const t = state?.t ?? 0;
      const st = state?.regionStates[`drive-${index}`];
      if (st === "ok" || st === "rebuilding") {
        setEvents((evs) => [...evs, { atMin: t, action: "fail-drive", index }]);
      } else if (st === "failed") {
        setEvents((evs) => [...evs, { atMin: t, action: "replace-drive", index }]);
      }
    },
    [state],
  );

  const controllerClick = useCallback(() => {
    const t = state?.t ?? 0;
    const alive = state?.controllersAlive ?? 2;
    setEvents((evs) => [
      ...evs,
      {
        atMin: t,
        action: alive < config.controllers ? "restore-controller" : "fail-controller",
      },
    ]);
  }, [state, config.controllers]);

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEvents(g.scenario.events);
    setDurationMin(g.scenario.durationMin);
    setTickMinutes(g.scenario.tickMinutes);
    setCursor(0);
    setRunning(true);
    // Each scenario is narrated at its own pace, and the fast speeds skip
    // the moment the narration asks you to watch. Start every one at ×1.
    setSpeed(1);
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
  // staged failures ride in the start's events.
  const loadLabStart = useCallback((lab: Lab) => {
    setActiveScenarioId(null);
    setConfig(lab.start.config);
    setWorkload(lab.start.workload);
    setEvents(lab.start.events);
    setDurationMin(lab.start.durationMin);
    setTickMinutes(lab.start.tickMinutes);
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
  const fmtT = (t: number) =>
    // Hours stay readable to two days, so t+25 h is not rounded to "1.0 d".
    t >= 2880 ? `${(t / 1440).toFixed(1)} d` : t >= 60 ? `${(t / 60).toFixed(1)} h` : `${t} min`;

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>PowerVault ME5 · RAID Physics</h1>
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
            className={driveModelOpen ? "active nav-drive-model" : "nav-drive-model"}
            onClick={() => {
              setDriveModelOpen(!driveModelOpen);
              writeHash(driveModelOpen ? "" : "#drive-model");
            }}
          >
            Drive model
          </button>
        </nav>
        <span className="sub">
          {state
            // A lost controller is a degraded array too: redundancy is gone
            // even though every drive is present.
            ? `t+${fmtT(state.t)} · ${state.online ? (state.degraded || state.controllersAlive < config.controllers ? "DEGRADED" : "online") : "OFFLINE"} · ${state.servedKiops.toFixed(1)}k IOPS`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Drives set the budget · RAID sets the write tax · failures turn time into risk</h2>
        {/* Leveled by the backend: the enclosure overview, at the reader's level. */}
        <p>{anatomy?.overview ?? ""}</p>
        <p>
          IOPS means I/O operations per second. Constants are estimates and
          say so.
        </p>
      </div>

      {driveModelOpen && (
        <DriveModelPanel
          onClose={() => {
            setDriveModelOpen(false);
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

        {/* Center — enclosure + playback + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <ArrayView
                anatomy={anatomy}
                state={state}
                selected={regionId}
                onSelect={setRegionId}
                onDriveClick={driveClick}
                onControllerClick={controllerClick}
                showRebuildFlows
                raidLevel={config.raidLevel}
                driveTb={config.driveTb}
                adaptWidth={config.adaptWidth ?? 8}
                allocatedPct={config.allocatedPct ?? 100}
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
              twin="PhysicsME5"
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
                <div className="mini">No events yet — fail something.</div>
              )}
              {visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  t+{fmtT(e.t)} — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            What we don't model: write coalescing (the write cache is one
            fill level, and its size and acknowledgement time are
            estimates), auto-tiering, snapshots, thin provisioning, stripe geometry, disk-group size
            limits (the sim builds one group from every drive, where a real
            ME5 caps a RAID 6 group at 10 drives and a RAID 10 group at 16
            and would split 24 drives into several groups, each paying its
            own parity, so usable capacity here reads high), SAS topology,
            multipathing, and RAID 10's lucky second failures (the model
            takes the unlucky mirror and says so). Drive IOPS, rebuild
            rates, and the controller ceiling are estimates pending
            calibration against Dell's ME5 documentation — every constant
            carries a source tag in the backend's table.
          </div>
        </div>

        {/* Right — workload, run controls, instruments, charts */}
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
              Offered load {workload.offeredKiops} kIOPS
              <input
                type="range" min={0} max={500} step={0.5}
                value={workload.offeredKiops}
                onChange={(e) =>
                  setWorkload({ ...workload, offeredKiops: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Read share {workload.readPct}% (writes {100 - workload.readPct}%)
              <input
                type="range" min={0} max={100} value={workload.readPct}
                onChange={(e) =>
                  setWorkload({ ...workload, readPct: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Block size {workload.blockKb} KB
              <input
                type="range" min={1} max={1024} value={workload.blockKb}
                onChange={(e) =>
                  setWorkload({ ...workload, blockKb: +e.target.value })
                }
              />
            </label>
          </div>
          <div className="an-panel">
            <h2>Run</h2>
            <label className="field">
              Duration {fmtT(durationMin)}
              <input
                type="range" min={60} max={20160} step={60}
                value={durationMin}
                onChange={(e) => setDurationMin(+e.target.value)}
              />
            </label>
            <label className="field">
              Tick {tickMinutes} min
              <input
                type="range" min={1} max={120} value={tickMinutes}
                onChange={(e) => setTickMinutes(+e.target.value)}
              />
              <span className="mini">
                Storage time is long — rebuilds are days. Coarser ticks let
                one run hold a whole rebuild window.
              </span>
            </label>
            <div className="btnrow">
              <button onClick={controllerClick}>
                {state && state.controllersAlive < config.controllers
                  ? "Restore controller"
                  : "Fail a controller now"}
              </button>
            </div>
          </div>
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            controllersConfigured={config.controllers}
            durability={result?.summary.durability ?? null}
            adapt={result?.summary.adapt ?? null}
            readCache={result?.summary.readCache ?? null}
          />
          <StripCharts trace={trace} cursor={cursor} />
        </div>
      </div>
    </div>
  );
}
