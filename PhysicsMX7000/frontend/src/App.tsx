import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchConfigPresets,
  fetchConstants,
  fetchExplain,
  fetchScenarios,
  fetchWorkloadPresets,
  simulate,
} from "./api";
import { baysAt } from "./bays";
import { BuildPanel } from "./components/BuildPanel";
import { ChassisView } from "./components/ChassisView";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { StripCharts } from "./components/StripCharts";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ChassisConfig,
  ChassisMap,
  ConfigPreset,
  Environment,
  Explain,
  GuidedScenario,
  Scenario,
  SimEvent,
  SimResponse,
  SledLoad,
  Workload,
  WorkloadPreset,
} from "./types";

// The simulation is precomputed by the pure backend engine (the repo's
// scenario→trace pattern); this component owns only the playback clock
// and the scenario state. Interactive mid-run actions (kill a fan, drop a
// feed) become timed events at the current cursor.

const DEFAULT_CONFIG: ChassisConfig = {
  sleds: Array.from({ length: 8 }, () => ({
    kind: "compute" as const, cpuTdpW: 205, dimms: 16, drives: 2, ownerSlot: null,
  })),
  psuCount: 6,
  redundancy: "grid",
  powerCapW: 0,
};
const DEFAULT_LOAD: SledLoad = { cpuPct: 50, memPct: 40, storagePct: 30 };
const DEFAULT_WORKLOAD: Workload = {
  loads: Array.from({ length: 8 }, () => ({ ...DEFAULT_LOAD })),
};
const DEFAULT_ENV: Environment = { inletC: 22 };

const SPEEDS = [1, 10, 60];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: noisy-neighbor, grid-feed-loss, nplus1-feed-loss, fan-bill,
// composability, power-cap, pulled-without-a-blank). Returns null when the hash names no scenario.
function scenarioIdFromHash(): string | null {
  const m = window.location.hash.match(/#scenario=([a-z0-9_+-]+)(?:&t=\d+)?$/i);
  return m ? m[1] : null;
}

// Optional moment in the run: /#scenario=<id>&t=<seconds> opens the guided
// scenario paused at that second (clamped to the run), so a link can point
// at the tick that makes its point. Null when the hash names no moment.
function scenarioTimeFromHash(): number | null {
  const m = window.location.hash.match(/#scenario=[a-z0-9_+-]+&t=(\d+)$/i);
  return m ? Number(m[1]) : null;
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
  // Held by id so a reading-level refetch swaps in the re-leveled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<ChassisConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [environment, setEnvironment] = useState<Environment>(DEFAULT_ENV);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationS, setDurationS] = useState(900);
  const [loadSlot, setLoadSlot] = useState(0);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(1);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Which split of the fan watts is shown: the fair bill (by need) or the
  // split by sled power. One value for the Instruments bars and the map's
  // ribbons; the toggle stays in Instruments.
  const [billMode, setBillMode] = useState<"need" | "power">("need");
  // The PSU efficiency curve the engine uses, for the map's sparkline.
  const [psuCurve, setPsuCurve] = useState<[number, number][]>([]);
  // The estimate the engine uses for an open bay, quoted where one is shown.
  const [openBayG, setOpenBayG] = useState<number | null>(null);
  // A #scenario=<id>&t=<seconds> link waiting for that scenario's trace.
  const pendingSeek = useRef<{ config: ChassisConfig; t: number } | null>(null);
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
    // The map draws without the sparkline if the constants cannot be read.
    fetchConstants()
      .then((c) => {
        setPsuCurve(c.psuEfficiencyCurve);
        setOpenBayG(c.constants.open_bay_conductance?.value ?? null);
      })
      .catch(() => setPsuCurve([]));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, workload, environment, durationS, events }),
    [config, workload, environment, durationS, events],
  );

  // Debounced re-simulation on any scenario change.
  const debounce = useRef<number | null>(null);
  useEffect(() => {
    if (debounce.current !== null) clearTimeout(debounce.current);
    debounce.current = window.setTimeout(() => {
      simulate(scenario)
        .then((r) => {
          setResult(r);
          const seek = pendingSeek.current;
          if (seek && seek.config === scenario.config) {
            // The trace is one state per second from t = 0.
            pendingSeek.current = null;
            setRunning(false);
            setCursor(Math.max(0, Math.min(seek.t, r.trace.length - 1)));
          } else {
            setCursor((c) => Math.min(c, r.trace.length - 1));
          }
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

  // Dead fans at the current cursor, derived from the event list.
  const deadFans = useMemo(() => {
    const dead = new Set<number>();
    const t = state?.t ?? 0;
    for (const e of events) {
      if (e.atS <= t && e.index != null) {
        if (e.action === "kill-fan") dead.add(e.index);
        if (e.action === "restore-fan") dead.delete(e.index);
      }
    }
    return dead;
  }, [events, state]);

  // What is in each bay at the cursor: pulls and inserts replayed.
  const bays = useMemo(
    () => baysAt(config.sleds, events, state?.t ?? 0),
    [config, events, state],
  );
  const emptyBays = useMemo(
    () => new Set(bays.flatMap((b, i) => (b.kind === "empty" ? [i] : []))),
    [bays],
  );
  const openBays = useMemo(
    () => new Set(bays.flatMap((b, i) => (b.open ? [i] : []))),
    [bays],
  );
  const storageBays = useMemo(
    () => new Set(bays.flatMap((b, i) => (b.kind === "storage" ? [i] : []))),
    [bays],
  );
  // The CSV takes its columns from the first tick, and bypassPct is only
  // sent when non-zero: fill the zeros when the run has any.
  const csvTrace = useMemo(
    () =>
      trace.some((s) => s.bypassPct)
        ? trace.map((s) => ({ ...s, bypassPct: s.bypassPct ?? 0 }))
        : trace,
    [result],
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

  const addEvent = (e: Omit<SimEvent, "atS">) => {
    setEvents((evs) => [...evs, { ...e, atS: state?.t ?? 0 }]);
  };

  const applyGuided = useCallback((g: GuidedScenario, atS: number | null = null) => {
    setActiveScenarioId(g.id);
    writeHash(atS === null ? `#scenario=${g.id}` : `#scenario=${g.id}&t=${atS}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEnvironment(g.scenario.environment);
    setEvents(g.scenario.events);
    setDurationS(g.scenario.durationS);
    setCursor(0);
    setRunning(atS === null);
    pendingSeek.current = atS === null ? null : { config: g.scenario.config, t: atS };
  }, []);

  // Apply a #scenario= deep link once the scenario list first arrives, and
  // follow the hash afterwards (a link typed into an open tab, back button).
  const hashApplied = useRef(false);
  useEffect(() => {
    if (hashApplied.current || scenarios.length === 0) return;
    hashApplied.current = true;
    const id = scenarioIdFromHash();
    const g = scenarios.find((x) => x.id === id);
    if (g) applyGuided(g, scenarioTimeFromHash());
  }, [scenarios, applyGuided]);
  useEffect(() => {
    const onHash = () => {
      const id = scenarioIdFromHash();
      const g = scenarios.find((x) => x.id === id);
      if (g) applyGuided(g, scenarioTimeFromHash());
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
    setEvents([]);
    setActiveScenario(null);
    setCursor(0);
    setRunning(true);
  };

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.t <= (state?.t ?? 0));
  const load = workload.loads[loadSlot] ?? DEFAULT_LOAD;
  // The load the engine is actually running on the edited sled at the
  // cursor: the starting dials, overridden by any timed event so far
  // (same replay the engine does — latest due event wins).
  const eventLoad = useMemo(() => {
    const t = state?.t ?? 0;
    let hit: { atS: number; load: SledLoad } | null = null;
    for (const e of [...events].sort((a, b) => a.atS - b.atS)) {
      if (e.atS > t || !e.load) continue;
      if (
        (e.action === "set-sled-load" && e.index === loadSlot) ||
        e.action === "set-all-load"
      ) {
        hit = { atS: e.atS, load: e.load };
      }
    }
    return hit;
  }, [events, state, loadSlot]);
  // Clicking a sled bay on the map also makes it the edited/readout sled.
  const selectRegion = (id: string | null) => {
    setRegionId(id);
    const m = id?.match(/^sled-(\d)$/);
    if (m) setLoadSlot(Number(m[1]) - 1);
  };
  const setLoad = (patch: Partial<SledLoad>) => {
    setWorkload({
      loads: workload.loads.map((l, i) => (i === loadSlot ? { ...l, ...patch } : l)),
    });
  };

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>MX7000 Shared Infrastructure</h1>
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
            ? `t+${state.t}s · ${state.poweredOn ? "running" : "DARK"} · ${state.acPowerW.toFixed(0)} W wall`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Eight sleds bring the heat. The chassis brings everything else.</h2>
        <p>
          The PowerEdge MX7000 is a 7U modular chassis: up to eight compute
          or storage sleds sharing nine fans, up to six pooled 3000 W power
          supplies, and two fabrics. Nothing in that list belongs to any
          sled — so one hot neighbor spins the fans for everyone, redundancy
          is a policy about which failure leaves the pool alive, and a
          storage sled follows whichever compute sled owns it. Load the bays
          unevenly, drop an AC feed, reassign the drives, and watch who pays
          for whom. Chassis facts are Dell's; most physics constants are
          labeled estimates.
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

        {/* Center — chassis + playback + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <ChassisView
                anatomy={anatomy}
                state={state}
                deadFans={deadFans}
                emptyBays={emptyBays}
                storageBays={storageBays}
                openBays={openBays}
                selected={regionId}
                onSelect={selectRegion}
                redundancy={config.redundancy}
                psuCount={config.psuCount}
                onToggleFan={toggleFan}
                billMode={billMode}
                psuCurve={psuCurve}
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
              twin="PhysicsMX7000"
              scenarioId={activeScenarioId}
              scenario={scenario}
              trace={csvTrace}
              cursor={cursor}
              sel={regionId}
              level={level}
              notice={shared.notice}
            />
            <div className="btnrow">
              <button onClick={() => addEvent({ action: "lose-feed", index: 0 })}>
                Lose feed A now
              </button>
              <button onClick={() => addEvent({ action: "lose-feed", index: 1 })}>
                Lose feed B now
              </button>
              <button onClick={() => addEvent({ action: "kill-psu" })}>
                Kill a PSU now
              </button>
            </div>
            <div className="btnrow bay-actions">
              {bays[loadSlot].kind !== "empty" ? (
                <>
                  <button onClick={() => addEvent({ action: "pull-sled", index: loadSlot, value: 0 })}>
                    Pull sled {loadSlot + 1}, no blank
                  </button>
                  <button onClick={() => addEvent({ action: "pull-sled", index: loadSlot, value: 1 })}>
                    Pull sled {loadSlot + 1}, fit a blank
                  </button>
                </>
              ) : (
                <>
                  <button
                    onClick={() =>
                      addEvent({ action: "pull-sled", index: loadSlot, value: bays[loadSlot].open ? 1 : 0 })
                    }
                  >
                    {bays[loadSlot].open ? "Fit a blank in" : "Remove the blank from"} bay {loadSlot + 1}
                  </button>
                  {bays[loadSlot].pulled && (
                    <button onClick={() => addEvent({ action: "insert-sled", index: loadSlot })}>
                      Put sled {loadSlot + 1} back
                    </button>
                  )}
                </>
              )}
            </div>
            {!!state?.bypassPct && (
              <div className="mini rule-warning bypass-note">
                {state.bypassPct.toFixed(1)} % of the fans' air is leaving through{" "}
                {openBays.size > 1 ? "open bays" : "the open bay"} and cooling nothing.
                The figure rests on this simulator's estimate that an open bay passes{" "}
                {openBayG ?? "several"} times the air of a filled one. Dell requires a
                blank in every empty bay and publishes no airflow figure.
              </div>
            )}
            {selectedRegion && (
              <div className="mini region-card">
                <strong>
                  {selectedRegion.kind === "power"
                    ? `${selectedRegion.label.split("·")[0]} (feed ${
                        config.redundancy === "grid"
                          ? selectedRegion.label.split("·")[1]
                          : "A under this policy"
                      })`
                    : selectedRegion.label}
                  .
                </strong>{" "}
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
            What we don't model: CFD, per-slot airflow steering, fabric
            traffic, sled-level BMCs, acoustics beyond rpm as proxy. Chassis
            facts (8 bays, 9 fans, up to 6× 3000 W PSUs, grid redundancy)
            are from Dell's MX7000 documentation; most physics constants
            are estimates and each carries a source tag in the backend's
            constants table.
          </div>
        </div>

        {/* Right — per-sled workload, environment, instruments, charts */}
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
            <div className="field">
              Editing sled {loadSlot + 1}. Pick a sled here, on the chassis
              map, or in the per-sled list under Instruments.
              <div className="sled-picker" role="group" aria-label="Sled to edit">
                {config.sleds.map((_, i) => (
                  <button
                    key={i}
                    className={i === loadSlot ? "active" : ""}
                    aria-pressed={i === loadSlot}
                    onClick={() => setLoadSlot(i)}
                  >
                    {i + 1}
                  </button>
                ))}
              </div>
            </div>
            {(
              [
                ["CPU", "cpuPct"],
                ["Memory", "memPct"],
                ["Storage", "storagePct"],
              ] as const
            ).map(([label, key]) => (
              <label key={key} className="field">
                {label} starting load {load[key]}%
                {eventLoad ? ` · running ${eventLoad.load[key]}% now` : ""}
                <input
                  type="range" min={0} max={100} value={load[key]}
                  onChange={(e) => setLoad({ [key]: +e.target.value })}
                />
              </label>
            ))}
            {eventLoad && (
              <div className="mini">
                A timed event at t+{eventLoad.atS}s set sled {loadSlot + 1} to
                CPU {eventLoad.load.cpuPct}% · memory {eventLoad.load.memPct}%
                · storage {eventLoad.load.storagePct}%. The dials set the
                load the run starts with; Reset clears the events.
              </div>
            )}
            <div className="mini">
              Sled {loadSlot + 1}:{" "}
              {bays[loadSlot].kind === "compute"
                ? `compute, ${state ? state.sledPowerW[loadSlot].toFixed(0) : "—"} W`
                : bays[loadSlot].kind === "storage"
                  ? config.sleds[loadSlot]?.ownerSlot != null
                    ? `storage — follows sled ${config.sleds[loadSlot]?.ownerSlot}'s storage dial`
                    : "storage — no owner, so no workload to follow"
                  : bays[loadSlot].open
                    ? "open bay, no blank"
                    : "empty bay, blank fitted"}
            </div>
          </div>
          <div className="an-panel">
            <h2>Environment</h2>
            <label className="field">
              Inlet {environment.inletC} °C
              <input
                type="range" min={15} max={45} value={environment.inletC}
                onChange={(e) =>
                  setEnvironment({ ...environment, inletC: +e.target.value })
                }
              />
              <span className="mini">
                ASHRAE A2: recommended ≤27 °C
              </span>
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
                Air density from the inlet's temperature
              </span>
            </label>
            <label className="field">
              Duration {durationS}s
              <input
                type="range" min={120} max={1800} step={60} value={durationS}
                onChange={(e) => setDurationS(+e.target.value)}
              />
            </label>
          </div>
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            sledKinds={bays.map((b) => b.kind)}
            openBays={openBays}
            selectedSlot={loadSlot}
            onSelectSlot={setLoadSlot}
            summary={result?.summary ?? null}
            billMode={billMode}
            onBillMode={setBillMode}
          />
          <StripCharts trace={trace} cursor={cursor} />
        </div>
      </div>
    </div>
  );
}
