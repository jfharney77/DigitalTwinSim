import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchMedia,
  type ProductMediaWire,
  fetchAnatomy,
  fetchConfigPresets,
  fetchConstants,
  fetchExplain,
  fetchScenarios,
  simulate,
} from "./api";
import { BuildPanel } from "./components/BuildPanel";
import { ComparePanel } from "./components/ComparePanel";
import { ExpectedPanel } from "./components/ExpectedPanel";
import { ReplacePanel } from "./components/ReplacePanel";
import { ProductGallery } from "./components/ProductGallery";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { LifecycleView } from "./components/LifecycleView";
import { StripCharts } from "./components/StripCharts";
import { Timeline, bandsWhere } from "./components/Timeline";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ConfigPreset,
  Explain,
  GuidedScenario,
  LifecycleConfig,
  LifecycleMap,
  Scenario,
  SimEvent,
  SimResponse,
} from "./types";

const DEFAULT_CONFIG: LifecycleConfig = {
  product: "telecomblocks", sites: 100, deployMode: "blocks",
  extendedTemp: true, spareCapacity: true, remoteRemediation: true,
  subscribersPerSiteK: 20, batteryReplaceable: true, ramSocketed: true,
  chassisRecycled: true, portsModular: true, grid: "average",
  firstOwnerYears: 4, annualKwh: 60, secondLifeOutcome: "likely",
};

const DEFAULT_EVENTS: SimEvent[] = [
  { atD: 10, action: "deploy-sites", value: 50 },
  { atD: 40, action: "deploy-sites", value: 50 },
];

const SPEEDS = [1, 7, 30];

function sameConfig(a: LifecycleConfig, b: LifecycleConfig): boolean {
  return (Object.keys(a) as (keyof LifecycleConfig)[]).every((k) => a[k] === b[k]);
}

// Duration follows the product: rollouts run a year, lifecycles eight.
// Applied when the reader picks a product or preset — never as an effect,
// which would overwrite a guided scenario's own duration.
const durationFor = (product: LifecycleConfig["product"]) =>
  product === "circulardesign" ? 2920 : 365;

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: hundred-sites, heatwave, friday-patch,
// sealed-vs-serviceable, grid-matters, battery-year). Returns null when the
// hash names no scenario.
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

  const [anatomy, setAnatomy] = useState<LifecycleMap | null>(null);
  const [configPresets, setConfigPresets] = useState<ConfigPreset[]>([]);
  const [media, setMedia] = useState<Record<string, ProductMediaWire>>({});
  const [gridKg, setGridKg] = useState<Partial<Record<LifecycleConfig["grid"], number>>>({});
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch re-renders the narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<LifecycleConfig>(DEFAULT_CONFIG);
  const [events, setEvents] = useState<SimEvent[]>(DEFAULT_EVENTS);
  const [durationD, setDurationD] = useState(365);

  const [result, setResult] = useState<SimResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(true);
  const [speed, setSpeed] = useState(7);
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
    // The Grid block reads its intensity from here; without it the block
    // shows its color and no figure.
    fetchConstants()
      .then((c) =>
        setGridKg({
          clean: c.grid_clean_kg_kwh?.value,
          average: c.grid_average_kg_kwh?.value,
          coal: c.grid_coal_kg_kwh?.value,
        }),
      )
      .catch(() => {});
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, durationD, events }),
    [config, durationD, events],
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

  // A/B compare: the same scenario run on a second preset's configuration.
  // On the laptop map the two ledgers are drawn on one scale.
  const [comparePresetId, setComparePresetId] = useState("");
  const [ghost, setGhost] = useState<SimResponse | null>(null);
  const comparePreset =
    configPresets.find(
      (p) => p.id === comparePresetId && p.config.product === config.product,
    ) ?? null;
  useEffect(() => {
    if (!comparePreset) {
      setGhost(null);
      return;
    }
    let stale = false;
    simulate({ ...scenario, config: comparePreset.config })
      .then((r) => {
        if (!stale) setGhost(r);
      })
      .catch(() => {
        if (!stale) setGhost(null);
      });
    return () => {
      stale = true;
    };
  }, [comparePreset, scenario]);
  // The foil of the preset whose configuration this is, if it is one.
  const foilFor = useCallback(
    (c: LifecycleConfig) =>
      configPresets.find((p) => sameConfig(p.config, c))?.comparePresetId ?? "",
    [configPresets],
  );

  const trace = result?.trace ?? [];
  const state = trace[cursor] ?? null;

  useEffect(() => {
    if (!running || trace.length === 0) return;
    const id = window.setInterval(() => {
      setCursor((c) => Math.min(c + Math.max(1, Math.round(speed / 2)), trace.length - 1));
    }, 500);
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  const nowEvent = (e: Omit<SimEvent, "atD">) => {
    setEvents((evs) => [...evs, { atD: state?.tD ?? 0, ...e }]);
  };

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setEvents(g.scenario.events);
    setDurationD(g.scenario.durationD);
    setCursor(0);
    setRunning(true);
  }, []);
  // A laptop scenario built on a preset loads that preset's foil, so the
  // ledger draws both bars. Telecom scenarios leave the compare off. An
  // effect, because a deep link can apply before the presets arrive.
  const guidedConfig = activeScenario?.scenario.config ?? null;
  useEffect(() => {
    if (!guidedConfig) return;
    setComparePresetId(
      guidedConfig.product === "circulardesign" ? foilFor(guidedConfig) : "",
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeScenarioId, foilFor]);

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
  // Inside a lab the run length and the placed events are part of the
  // problem, so a preset changes the dials and leaves them alone.
  const inLab = labsOpen && activeLab !== null;

  const pickProduct = (c: LifecycleConfig) => {
    if (c.product !== config.product) {
      setDurationD(durationFor(c.product));
      setEvents(c.product === "telecomblocks" ? DEFAULT_EVENTS : []);
      setActiveScenario(null);
      setCursor(0);
      setComparePresetId("");
    }
    setConfig(c);
  };

  const coldStart = () => {
    setEvents([]);
    setActiveScenario(null);
    setCursor(0);
    setRunning(true);
  };

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.tD <= (state?.tD ?? 0));
  const telecom = config.product === "telecomblocks";

  const pins = (result?.log ?? []).map((e) => ({
    i: e.tD,
    severity: e.severity,
    message: e.message,
  }));
  const bands = [
    ...bandsWhere(trace, (s) => s.updating, "#2596be", "update rolling"),
    ...bandsWhere(trace, (s) => s.sitesUp < s.sitesTotal, "#c8281e", "sites dark"),
    ...bandsWhere(trace, (s) => s.onSecondLife, "#7fbf5a", "second life"),
    ...bandsWhere(trace, (s) => !s.deviceAlive, "#5a6b82", "device recycled"),
  ];

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>Telecom &amp; Sustainability · Lifecycle</h1>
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
            ? telecom
              ? `day ${state.tD} · coverage ${state.coveragePct.toFixed(0)}%`
              : `expected ${result?.summary.expectedCarbonPerUsefulYear?.toFixed(0) ?? "—"} kg/useful-yr`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Networks built in bundles, laptops judged in decades</h2>
        <p>
          Two lifecycles, one honesty rule. Telecom Infrastructure Blocks
          prices the integration project the bundle replaces (A×B×C
          version combinations always find someone) and lets a heatwave
          separate the extended-temperature fleet from the one that saved
          on the spec sheet. Circular Design makes four design choices —
          screwed or glued, socketed or soldered, modular or integrated,
          recycled or virgin — then accounts eight years of consequences
          into one uncheatable number: carbon per useful-year. Every
          carbon figure is a labeled estimate; Dell's PCF reports are the
          calibration homework.
        </p>
        {/* The anatomy overview is authored at every reading level; it is
            what the reading-level control changes on this page. */}
        {anatomy?.overview && <p className="hero-overview">{anatomy.overview}</p>}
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
              pickProduct({ ...config, product: p as LifecycleConfig["product"] })
            }
          />
          <BuildPanel
            config={config}
            presets={configPresets}
            validations={result?.validations ?? []}
            onChange={pickProduct}
            onPreset={(p) => {
              setConfig(p.config);
              setCursor(0);
              setActiveScenario(null);
              setComparePresetId(p.comparePresetId ?? "");
              if (inLab && p.config.product === config.product) return;
              setDurationD(durationFor(p.config.product));
              setEvents(p.config.product === "telecomblocks" ? DEFAULT_EVENTS : []);
            }}
          />
          <div className="an-panel compare-pick">
            <h2>Compare (A/B)</h2>
            <select
              aria-label="Preset to compare against"
              value={comparePreset ? comparePresetId : ""}
              onChange={(e) => setComparePresetId(e.target.value)}
              style={{ width: "100%" }}
            >
              <option value="">— off —</option>
              {configPresets
                .filter((p) => p.config.product === config.product)
                .map((p) => (
                  <option key={p.id} value={p.id}>vs {p.name}</option>
                ))}
            </select>
          </div>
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
              <LifecycleView
                anatomy={anatomy}
                state={state}
                selected={regionId}
                onSelect={setRegionId}
                ledger={
                  telecom
                    ? null
                    : {
                        trace,
                        log: result?.log ?? [],
                        cursor,
                        gridKgPerKwh: gridKg[config.grid] ?? null,
                        compare:
                          ghost && comparePreset
                            ? { name: comparePreset.name, trace: ghost.trace, log: ghost.log }
                            : null,
                      }
                }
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
              twin="PhysicsLifecycle"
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
                <div className="mini">Nothing yet.</div>
              )}
              {visibleLog.slice(-12).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  day {e.tD} — {e.message}
                </div>
              ))}
            </div>
          </div>
          <div className="mini footnote">
            All carbon figures are illustrative estimates for education —
            Dell publishes per-product PCF reports, the real calibration
            source. The 55 °C XR ceiling is Dell's published XR8000 rating; other telecom figures are estimates.
            Companions: DellNativeEdge (:5187) — telecom is its most
            extreme fleet; DellCircularDesign/initial_spec.md is the
            narrated-twin spec this half descends from.
          </div>
        </div>

        <div className="thermal-col">
          {telecom && (
            <div className="an-panel">
              <h2>Operate</h2>
              <div className="btnrow">
                <button onClick={() => nowEvent({ action: "deploy-sites", value: 50 })}>
                  Deploy 50 sites
                </button>
                <button onClick={() => nowEvent({ action: "heatwave", value: 48 })}>
                  Heatwave 48 °C
                </button>
                <button onClick={() => nowEvent({ action: "bundle-update" })}>
                  Roll an update
                </button>
              </div>
            </div>
          )}
          {!telecom && result?.summary.secondLife && (
            <ExpectedPanel
              summary={result.summary}
              firstOwnerYears={config.firstOwnerYears}
            />
          )}
          <Instruments
            state={state}
            explains={explains}
            explainOn={explainOn}
            telecom={telecom}
          />
          {!telecom && result?.summary.replacement && (
            <ReplacePanel
              replacement={result.summary.replacement}
              curve={result.summary.refreshCurve ?? []}
              explain={explains.find((e) => e.id === "keep-or-replace") ?? null}
              explainOn={explainOn}
            />
          )}
          {ghost && result && comparePreset && (
            <ComparePanel
              aName="current build"
              bName={comparePreset.name}
              headline={telecom ? "integration hours" : "total carbon"}
              unit={telecom ? "h" : "kgCO2e"}
              a={trace.map((s) => (telecom ? s.integrationHoursCum : s.totalCarbonKg))}
              b={ghost.trace.map((s) => (telecom ? s.integrationHoursCum : s.totalCarbonKg))}
              deltas={
                telecom
                  ? [
                      { label: "integration hours", a: result.summary.integrationHours, b: ghost.summary.integrationHours, unit: "h" },
                      { label: "version mismatches", a: result.summary.mismatchEvents, b: ghost.summary.mismatchEvents, unit: "" },
                      { label: "lowest coverage", a: result.summary.minCoveragePct, b: ghost.summary.minCoveragePct, unit: "%" },
                    ]
                  : [
                      { label: "total carbon", a: result.summary.totalCarbonKg, b: ghost.summary.totalCarbonKg, unit: "kgCO2e" },
                      { label: "expected carbon per useful-year", a: result.summary.expectedCarbonPerUsefulYear ?? 0, b: ghost.summary.expectedCarbonPerUsefulYear ?? 0, unit: "kg/y" },
                      { label: "devices consumed", a: result.summary.devicesConsumed, b: ghost.summary.devicesConsumed, unit: "" },
                      { label: "e-waste", a: result.summary.ewasteKg, b: ghost.summary.ewasteKg, unit: "kg" },
                    ]
              }
            />
          )}
          <StripCharts trace={trace} cursor={cursor} telecom={telecom} />
        </div>
      </div>
    </div>
  );
}
