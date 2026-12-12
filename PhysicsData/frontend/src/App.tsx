import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchMedia,
  type ProductMediaWire,
  fetchAnatomy,
  fetchConfigPresets,
  fetchExplain,
  fetchScenarios,
  simulate,
} from "./api";
import { BuildPanel } from "./components/BuildPanel";
import { ProductGallery } from "./components/ProductGallery";
import { DataView } from "./components/DataView";
import { arrivalAt, pipeScale } from "./pipeLayout";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { StripCharts } from "./components/StripCharts";
import { Timeline, bandsWhere } from "./components/Timeline";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ConfigPreset,
  DataConfig,
  DataMap,
  Explain,
  GuidedScenario,
  Scenario,
  SimEvent,
  SimResponse,
  Workload,
} from "./types";

const DEFAULT_CONFIG: DataConfig = {
  product: "aidataplatform", ingestTbh: 20, processTbh: 6, indexTbh: 15,
  serveTbh: 30, gpuProcessing: false, gpuAnalytics: false, kvOffload: false,
  anomalyK: 3.0, weightCapacity: 40, weightPerformance: 40, weightConfig: 20,
};
const DEFAULT_WORKLOAD: Workload = {
  rawArrivalTbh: 8, gpuReadDemandTbh: 10, inferenceSessionsDemand: 60,
  longContextPct: 30, analyticsScanTbh: 20,
};

const SPEEDS = [1, 12, 48];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: find-the-bottleneck, kv-trick, stale-data,
// tune-the-detector, days-to-full, green-but-sick). Returns null when the
// hash names no scenario. An optional &h=<hour> opens it paused at that
// sim-hour (DCI-085: #scenario=days-to-full&h=72 is the hour the two
// forecast fits disagree).
function scenarioIdFromHash(): string | null {
  const m = window.location.hash.match(/#scenario=([a-z0-9_-]+)(?:&h=\d+)?$/i);
  return m ? m[1] : null;
}
function hourFromHash(): number | null {
  const m = window.location.hash.match(/#scenario=[a-z0-9_-]+&h=(\d+)$/i);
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

  const [anatomy, setAnatomy] = useState<DataMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [media, setMedia] = useState<Record<string, ProductMediaWire>>({});
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<DataConfig>(DEFAULT_CONFIG);
  const [workload, setWorkload] = useState<Workload>(DEFAULT_WORKLOAD);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationH, setDurationH] = useState(360);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(12);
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
    fetchConfigPresets()
      .then(setConfigPresets)
      .catch((e) => setError(String(e)));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, workload, durationH, events }),
    [config, workload, durationH, events],
  );

  const debounce = useRef<number | null>(null);
  const pendingHour = useRef<number | null>(null);
  useEffect(() => {
    if (debounce.current !== null) clearTimeout(debounce.current);
    debounce.current = window.setTimeout(() => {
      simulate(scenario)
        .then((r) => {
          setResult(r);
          // A deep-linked hour waits for a trace long enough to hold it.
          const want = pendingHour.current;
          if (want !== null && want <= r.trace.length - 1) pendingHour.current = null;
          setCursor((c) => Math.min(want ?? c, r.trace.length - 1));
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

  // The pipeline row's scale comes from the whole trace, so a pipe's width
  // stands still while the cursor moves and changes only with a rate (DCI-081).
  const pipeScaleForTrace = useMemo(
    () =>
      pipeScale(trace, [
        workload.rawArrivalTbh,
        ...events.flatMap((e) =>
          e.action === "set-workload" && e.workload ? [e.workload.rawArrivalTbh] : [],
        ),
      ]),
    [trace, workload, events],
  );

  useEffect(() => {
    if (!running || trace.length === 0) return;
    const id = window.setInterval(() => {
      setCursor((c) => Math.min(c + Math.max(1, Math.round(speed / 2)), trace.length - 1));
    }, 500);
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  const nowEvent = (e: Omit<SimEvent, "atH">) => {
    setEvents((evs) => [...evs, { atH: state?.tH ?? 0, ...e }]);
  };

  const applyGuided = useCallback((g: GuidedScenario, atHour: number | null = null) => {
    const hour = atHour !== null && atHour <= g.scenario.durationH ? atHour : null;
    setActiveScenarioId(g.id);
    writeHash(hour !== null ? `#scenario=${g.id}&h=${hour}` : `#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setWorkload(g.scenario.workload);
    setEvents(g.scenario.events);
    setDurationH(g.scenario.durationH);
    pendingHour.current = hour;
    setCursor(hour ?? 0);
    setRunning(hour === null);
  }, []);

  // Apply a #scenario= deep link once the scenario list first arrives, and
  // follow the hash afterwards (a link typed into an open tab, back button).
  const hashApplied = useRef(false);
  useEffect(() => {
    if (hashApplied.current || scenarios.length === 0) return;
    hashApplied.current = true;
    const id = scenarioIdFromHash();
    const g = scenarios.find((x) => x.id === id);
    if (g) applyGuided(g, hourFromHash());
  }, [scenarios, applyGuided]);
  useEffect(() => {
    const onHash = () => {
      const id = scenarioIdFromHash();
      const g = scenarios.find((x) => x.id === id);
      if (g) applyGuided(g, hourFromHash());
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
    setDurationH(lab.start.durationH);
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
  const visibleLog = (result?.log ?? []).filter((e) => e.tH <= (state?.tH ?? 0));
  const pipeline = config.product === "aidataplatform";

  const pins = (result?.log ?? []).map((e) => ({
    i: e.tH,
    severity: e.severity,
    message: e.message,
  }));
  const bands = [
    ...bandsWhere(trace, (s) => s.gpuIdleDueToDataPct > 5, "#e07b28", "GPUs starving"),
    ...bandsWhere(trace, (s) => s.freshnessLagH > 24, "#e8c33d", "stale data"),
    ...bandsWhere(trace, (s) => s.arrayFillPct > 80, "#c8281e", "capacity red zone"),
  ];

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>Data &amp; Observability</h1>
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
            ? pipeline
              ? `h+${state.tH} · ${state.throughputTbh.toFixed(1)} TB/h · idle ${state.gpuIdleDueToDataPct.toFixed(0)}%`
              : `h+${state.tH} · P ${state.precisionPct.toFixed(0)}% · R ${state.recallPct.toFixed(0)}%`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>The dataset's journey, and the console that watches it</h2>
        {anatomy?.overview ? (
          <p className="overview-lead">{anatomy.overview}</p>
        ) : (
          <p>
            A data pipeline moves only as fast as its slowest stage, and
            speeding that stage up hands the limit to something else.
            This simulator runs that pipeline and scores it on one
            number: how long the expensive computers sit idle waiting
            for data.
          </p>
        )}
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
            onSelect={(p) =>
              setConfig({ ...config, product: p as DataConfig["product"] })
            }
          />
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

        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <DataView
                anatomy={anatomy}
                state={state}
                pipe={
                  config.product === "aidataplatform" && state
                    ? {
                        scale: pipeScaleForTrace,
                        arrivalTbh: arrivalAt(workload, events, state.tH),
                      }
                    : null
                }
                selected={regionId}
                onSelect={setRegionId}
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
                  ×{s}h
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
              twin="PhysicsData"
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
                <div className="mini">Quiet — plant something.</div>
              )}
              {visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  h+{e.tH} — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            The analytics ×6 is Dell's "up to 6x" claim for Blackwell GPUs
            (May 2026); the processing ×6 is an estimate. Companions: DellCloudIQ (:5180) narrates the
            telemetry-to-insight pipeline; PhysicsCompute's data-feed
            slider and PhysicsStorage's Exascale gauge are this app's
            neighbors on both sides. Dashboards are the data layer a
            digital twin binds to — the suite's closing loop.
          </div>
        </div>

        <div className="thermal-col">
          <div className="an-panel">
            <h2>{pipeline ? "Demand" : "Inject (ground truth)"}</h2>
            {pipeline ? (
              <>
                <label className="field">
                  Raw arrival {workload.rawArrivalTbh} TB/h
                  <input
                    type="range" min={0} max={40} value={workload.rawArrivalTbh}
                    onChange={(e) =>
                      setWorkload({ ...workload, rawArrivalTbh: +e.target.value })
                    }
                  />
                </label>
                <label className="field">
                  GPU read demand {workload.gpuReadDemandTbh} TB/h
                  <input
                    type="range" min={0} max={60} value={workload.gpuReadDemandTbh}
                    onChange={(e) =>
                      setWorkload({ ...workload, gpuReadDemandTbh: +e.target.value })
                    }
                  />
                </label>
                <label className="field">
                  Long-context sessions {workload.inferenceSessionsDemand}
                  <input
                    type="range" min={0} max={500} step={10}
                    value={workload.inferenceSessionsDemand}
                    onChange={(e) =>
                      setWorkload({ ...workload, inferenceSessionsDemand: +e.target.value })
                    }
                  />
                </label>
                <div className="btnrow">
                  <button onClick={() => nowEvent({ action: "toggle-gpu-process" })}>
                    Toggle GPU processing
                  </button>
                  <button onClick={() => nowEvent({ action: "toggle-kv" })}>
                    Toggle KV offload
                  </button>
                </div>
              </>
            ) : (
              <div className="btnrow">
                <button onClick={() => nowEvent({ action: "inject-capacity" })}>
                  Plant capacity issue
                </button>
                <button onClick={() => nowEvent({ action: "inject-gray" })}>
                  Plant gray failure
                </button>
                <button onClick={() => nowEvent({ action: "inject-fan-drift" })}>
                  Plant fan drift
                </button>
                <button onClick={() => nowEvent({ action: "demand-change" })}>
                  Double demand
                </button>
                <button onClick={() => nowEvent({ action: "expand-capacity" })}>
                  Expand capacity
                </button>
              </div>
            )}
          </div>
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            product={config.product}
          />
          <StripCharts trace={trace} cursor={cursor} product={config.product} />
        </div>
      </div>
    </div>
  );
}
