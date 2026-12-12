import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchMedia,
  type ProductMediaWire,
  fetchAnatomy,
  fetchConfigPresets,
  fetchExplain,
  fetchIntro,
  fetchScenarios,
  fetchWorkloadPresets,
  simulate,
} from "./api";
import { BuildPanel } from "./components/BuildPanel";
import { ProductGallery } from "./components/ProductGallery";
import { FleetView } from "./components/FleetView";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { ScenarioVariants } from "./components/ScenarioVariants";
import { StripCharts } from "./components/StripCharts";
import { RolloutPanel } from "./components/RolloutPanel";
import { Timeline, bandsWhere } from "./components/Timeline";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ConfigPreset,
  Explain,
  FleetConfig,
  FleetMap,
  GuidedScenario,
  Intro,
  Scenario,
  SimEvent,
  SimResponse,
  Workload,
  WorkloadPreset,
} from "./types";

const DEFAULT_CONFIG: FleetConfig = {
  product: "vxrail", sites: 1, nodesPerSite: 8, opsMode: "automated",
  ftt: 1, stacks: 1, catalog: true, committedVms: 150, bufferPct: 30,
  demandCurve: "steady", siteClass: "store", twoNodeHa: true,
  wanReliable: true, testGate: true,
};
const DEFAULT_WORKLOAD: Workload = {
  vmsPerSite: 20, growthPctMonth: 3, vmSizeCapacity: 10,
};

// Playback speeds in sim-days per second of wall clock.
const SPEEDS = [1, 5, 15];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: rolling-upgrade, three-node-trap,
// catalog-vs-artisanal, spiky-demand, roll-out-500, disconnected,
// failed-in-test). Returns null when the hash names no scenario.
function scenarioIdFromHash(): string | null {
  const m = window.location.hash.match(/#scenario=([a-z0-9_-]+)(?:&day=\d+)?$/i);
  return m ? m[1] : null;
}

// #scenario=<id>&day=<N> opens the scenario paused on day N (DCI-066: the
// 3-node trap's exposure day is day 20). Null when the hash names no day.
function dayFromHash(): number | null {
  const m = window.location.hash.match(/#scenario=[a-z0-9_-]+&day=(\d+)$/i);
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

  const [anatomy, setAnatomy] = useState<FleetMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [media, setMedia] = useState<Record<string, ProductMediaWire>>({});
  const [workloadPresets, setWorkloadPresets] = useState<WorkloadPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [intro, setIntro] = useState<Intro | null>(null);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<FleetConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationD, setDurationD] = useState(180);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(5);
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

  useEffect(() => {
    fetchLabs().then(setLabs).catch((e) => setError(String(e)));
    fetchIntro().then(setIntro).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    Promise.all([fetchAnatomy(config.product), fetchScenarios(), fetchExplain()])
      .then(([an, sc, ex]) => {
        setAnatomy(an);
        setScenarios(sc);
        setExplains(ex);
      })
      .catch((e) => setError(String(e)));
  }, [level, config.product]);

  useEffect(() => {
    fetchMedia().then(setMedia).catch(() => {});
    Promise.all([fetchConfigPresets(), fetchWorkloadPresets()])
      .then(([cp, wp]) => {
        setConfigPresets(cp);
        setWorkloadPresets(wp);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, workload, durationD, events }),
    [config, workload, durationD, events],
  );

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

  useEffect(() => {
    if (!running || trace.length === 0) return;
    const id = window.setInterval(() => {
      setCursor((c) => Math.min(c + 1, trace.length - 1));
    }, Math.max(40, 1000 / speed));
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  // Playback stops at the end of the trace; Run from there replays it.
  useEffect(() => {
    if (running && trace.length > 0 && cursor >= trace.length - 1) setRunning(false);
  }, [running, cursor, trace.length]);

  const nowEvent = (e: Omit<SimEvent, "atD">) => {
    setEvents((evs) => [...evs, { atD: state?.tD ?? 0, ...e }]);
  };

  const applyGuided = useCallback((g: GuidedScenario, day: number | null = null) => {
    setActiveScenarioId(g.id);
    writeHash(day === null ? `#scenario=${g.id}` : `#scenario=${g.id}&day=${day}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEvents(g.scenario.events);
    setDurationD(g.scenario.durationD);
    // A day in the link opens the scenario paused there; without one it plays.
    setCursor(day === null ? 0 : Math.min(day, g.scenario.durationD));
    setRunning(day === null);
  }, []);

  // Apply a #scenario= deep link once the scenario list first arrives, and
  // follow the hash afterwards (a link typed into an open tab, back button).
  const hashApplied = useRef(false);
  useEffect(() => {
    if (hashApplied.current || scenarios.length === 0) return;
    hashApplied.current = true;
    const g = scenarios.find((x) => x.id === scenarioIdFromHash());
    if (g) applyGuided(g, dayFromHash());
  }, [scenarios, applyGuided]);
  useEffect(() => {
    const onHash = () => {
      const g = scenarios.find((x) => x.id === scenarioIdFromHash());
      if (g) applyGuided(g, dayFromHash());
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
    setEvents(lab.start.events);
    setDurationD(lab.start.durationD);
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
  const visibleLog = (result?.log ?? []).filter((e) => e.tD <= (state?.tD ?? 0));

  const pins = (result?.log ?? []).map((e) => ({
    i: e.tD,
    severity: e.severity,
    message: e.message,
  }));
  const bands = [
    ...bandsWhere(trace, (s) => s.updating, "#2596be", "update rolling"),
    ...bandsWhere(trace, (s) => s.exposure, "#c8281e", "exposure window"),
  ];

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>Cloud &amp; Edge Fleets · Operations</h1>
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
            ? `day ${state.tD} · ${state.adminHoursPerMonth.toFixed(0)} h/mo · ${state.availabilityPct.toFixed(2)}%`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Every click has a price, and it's paid in hours</h2>
        <p>{intro?.body ?? ""}</p>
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
        <div className="thermal-col">
          <ProductGallery
            media={media}
            selected={config.product}
            onSelect={(p) => {
              setConfig({ ...config, product: p as FleetConfig["product"] });
              setActiveScenario(null);
            }}
          />
          <BuildPanel
            config={config}
            presets={configPresets}
            validations={result?.validations ?? []}
            onChange={(c) => {
              if (c.product !== config.product) setActiveScenario(null);
              setConfig(c);
            }}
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
          </div>
        </div>

        <div className="thermal-col thermal-center">
          {activeScenario && (
            <div className="an-panel scenario-brief">
              <h2>{activeScenario.title}</h2>
              <div className="mini scenario-narration">
                {activeScenario.narration.map((p, i) => (
                  <p key={i}>{p}</p>
                ))}
                <ScenarioVariants
                  guided={activeScenario}
                  current={config}
                  onLoad={(c) => {
                    setConfig(c);
                    setCursor(0);
                    setRunning(true);
                  }}
                />
                <p className="scenario-question">? {activeScenario.question}</p>
              </div>
            </div>
          )}
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <FleetView
                anatomy={anatomy}
                state={state}
                selected={regionId}
                onSelect={setRegionId}
              />
            )}
            <div className="btnrow playback-row">
              <button
                className="primary"
                onClick={() => {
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
                  title={`${s} sim-day${s === 1 ? "" : "s"} per second`}
                  onClick={() => setSpeed(s)}
                >
                  ×{s}d
                </button>
              ))}
              <button onClick={coldStart}>Reset</button>
              <Timeline
                length={trace.length}
                cursor={cursor}
                onScrub={(i) => {
                  setRunning(false);
                  setCursor(i);
                }}
                pins={pins}
                bands={bands}
              />
            </div>
            <RunTools
              twin="PhysicsFleet"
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
                <div className="mini">Quiet so far — operate something.</div>
              )}
              {visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  day {e.tD} — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            Admin-hours and rates are estimates (sources in the constants
            table); the order-of-magnitude gaps are the claims. Narrated
            companions: DellVxRail (:5179), DellPrivateCloud (:5198),
            DellNativeEdge (:5187) — this app is their operations bill.
          </div>
        </div>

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
              VMs per site {workload.vmsPerSite}
              <input
                type="range" min={1} max={200} value={workload.vmsPerSite}
                onChange={(e) =>
                  setWorkload({ ...workload, vmsPerSite: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Growth {workload.growthPctMonth}%/month
              <input
                type="range" min={0} max={20} value={workload.growthPctMonth}
                onChange={(e) =>
                  setWorkload({ ...workload, growthPctMonth: +e.target.value })
                }
              />
            </label>
          </div>
          <div className="an-panel">
            <h2>Operate</h2>
            <div className="btnrow">
              <button onClick={() => nowEvent({ action: "node-fault" })}>
                Fault a node
              </button>
              <button onClick={() => nowEvent({ action: "cluster-update" })}>
                Run an update
              </button>
              {config.product === "nativeedge" && (
                <>
                  <button onClick={() => nowEvent({ action: "deploy-sites", value: 50 })}>
                    Deploy 50 sites
                  </button>
                  <button onClick={() => nowEvent({ action: "wan-outage", value: 7 })}>
                    WAN down 7 days
                  </button>
                </>
              )}
              {config.product === "automationstudio" && (
                <button onClick={() => nowEvent({ action: "bad-change" })}>
                  Push a bad change
                </button>
              )}
              {config.product === "apex" && (
                <button onClick={() => nowEvent({ action: "demand-spike", value: 2 })}>
                  Demand spike ×2
                </button>
              )}
            </div>
          </div>
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            product={config.product}
            glossary={intro?.glossary ?? []}
            glossaryOpen={level <= 3}
          />
          <StripCharts trace={trace} cursor={cursor} product={config.product} />
          {result?.rollout && (
            <RolloutPanel report={result.rollout} nodes={trace[0]?.nodesTotal ?? 0} />
          )}
        </div>
      </div>
    </div>
  );
}
