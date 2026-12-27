import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  fetchAls,
  fetchAnatomy,
  fetchConstants,
  fetchContrast,
  fetchLink,
  fetchExplain,
  fetchHdrWindow,
  fetchModelPresets,
  fetchScenarios,
  fetchViewing,
  fetchResponse,
  simulate,
} from "./api";
import { ContrastChart } from "./components/ContrastChart";
import { ResponseMatrixPanel } from "./components/ResponseMatrixPanel";
import { HdrWindowChart } from "./components/HdrWindowChart";
import { Instruments } from "./components/Instruments";
import { LabPanel } from "./components/LabPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { MonitorView } from "./components/MonitorView";
import { StripChart } from "./components/StripChart";
import { fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import { RunTools, useSharedRun } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  AlsRange,
  AlsResponse,
  ContentProfile,
  ContrastResponse,
  DisplayConfig,
  DownstreamPort,
  InputsResponse,
  Explain,
  GuidedScenario,
  HdrWindow,
  Lifecycle,
  ModelPreset,
  PanelMap,
  Scenario,
  SimEvent,
  SimResponse,
  ViewingResponse,
  ResponseMatrix,
} from "./types";

// The trace is precomputed by the pure backend engine; this component
// owns only the playback clock and the scenario state.

const DEFAULT_CONFIG: DisplayConfig = {
  model: "miniled-32", brightnessPct: 75, content: "mixed",
  localDimming: true, hubLaptopW: 0,
};
const DEFAULT_LIFECYCLE: Lifecycle = {
  hoursPerDay: 8, daysPerYear: 230, serviceYears: 6, gridKgco2PerKwh: 0.4,
};

const CONTENTS: ContentProfile[] = ["dark", "mixed", "bright", "hdr"];

// Per-class port ratings, read from GET /api/constants so the UI keeps no
// copy of the numbers (DCI-062, DCI-132).
const HUB_KEY: Record<string, string> = {
  "edge-27": "hub_max_w", "miniled-32": "hub_max_w",
  "ipsblack-40": "u40_hub_max_w", "ipsblack-27als": "als_hub_max_w",
  "ipsblack-27qhd": "qhd_hub_max_w", "va-34c": "va_hub_max_w",
};
const PORTS: Record<string, [DownstreamPort, string, string][]> = {
  "ipsblack-40": [
    ["tb4", "Thunderbolt 4 downstream", "u40_downstream_tb_w"],
    ["usbc1", "USB-C downstream 1", "u40_downstream_usbc_w"],
    ["usbc2", "USB-C downstream 2", "u40_downstream_usbc_w"],
  ],
  "ipsblack-27als": [["tb4", "Thunderbolt 4 downstream", "als_downstream_tb_w"]],
  "ipsblack-27qhd": [["usbc1", "USB-C downstream", "qhd_downstream_usbc_w"]],
  // DCI-312: the USB-A wattages are estimates (Dell lists none).
  "va-34c": [
    ["usbc1", "USB-C downstream", "va_downstream_usbc_w"],
    ["usba-bc", "USB-A with Battery Charging 1.2 (estimate)", "va_usba_bc_w"],
    ["usba", "USB-A (estimate)", "va_usba_w"],
  ],
};
const RANGES: AlsRange[] = ["low", "mid", "high"];

// DCI-062: each input's raw pixel rate against its link's payload. "DSC" is
// printed only where Dell's page names it for that input.
function InputsStrip({ data }: { data: InputsResponse }) {
  return (
    <div className="inputs-strip">
      <div className="mini">
        <strong>Inputs at {data.mode}</strong> — raw active pixels ÷ link
        payload (above 1 cannot travel uncompressed)
      </div>
      {data.inputs.map((r) => (
        <div key={r.input} className="inputs-row mini">
          <span className="inputs-name">{r.input}</span>
          <span>
            10-bit {r.budget10Bit.rawGbps.toFixed(2)} / {r.budget10Bit.payloadGbps.toFixed(2)} Gb/s
            = {r.budget10Bit.ratio.toFixed(2)}
            {" · "}8-bit {r.budget8Bit.ratio.toFixed(2)}
          </span>
          <span className={r.dscStated ? "inputs-dsc" : "inputs-silent"}>
            {r.dscStated ? "DSC (Dell's page)" : "Dell does not state"}
          </span>
        </div>
      ))}
      <div className="mini">{data.note} Read {data.readOn}.</div>
    </div>
  );
}
const SPEEDS = [1, 5, 20];

// Deep link to a guided scenario: /#scenario=<id> (ids from
// GET /api/scenarios: dark-mode, brightness-bill, hdr-burst, hub-meter,
// embodied-surprise). Returns null when the hash names no scenario.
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

  const [anatomy, setAnatomy] = useState<PanelMap | null>(null);
  const [presets, setPresets] = useState<ModelPreset[]>([]);
  const [scenarios, setScenarios] = useState<GuidedScenario[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [explainOn, setExplainOn] = useState(false);
  // Held by id so a reading-level refetch swaps in the re-levelled narration.
  const [activeScenarioId, setActiveScenarioId] = useState<string | null>(null);

  const [config, setConfig] = useState<DisplayConfig>(DEFAULT_CONFIG);
  const [lifecycle, setLifecycle] = useState<Lifecycle>(DEFAULT_LIFECYCLE);
  const [events, setEvents] = useState<SimEvent[]>([]);
  const [durationS, setDurationS] = useState(300);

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

  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchScenarios(), fetchExplain()])
      .then(([an, sc, ex]) => {
        setAnatomy(an);
        setScenarios(sc);
        setExplains(ex);
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const [hdrWindow, setHdrWindow] = useState<HdrWindow | null>(null);
  useEffect(() => {
    fetchHdrWindow().then(setHdrWindow).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchLabs().then(setLabs).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchModelPresets().then(setPresets).catch((e) => setError(String(e)));
  }, []);

  // The dimming floor the zone drawing sits undriven zones at. It is the
  // engine's constant, read once; the drawing keeps no copy of the number.
  const [zoneFloor, setZoneFloor] = useState<number | null>(null);
  const [consts, setConsts] = useState<Record<string, number>>({});
  useEffect(() => {
    fetchConstants()
      .then((c) => {
        setZoneFloor(c.constants.zone_floor_fraction?.value ?? null);
        setConsts(Object.fromEntries(
          Object.entries(c.constants).map(([k, v]) => [k, v.value])));
      })
      .catch((e) => setError(String(e)));
  }, []);
  const [links, setLinks] = useState<Record<string, InputsResponse>>({});
  const [als, setAls] = useState<AlsResponse | null>(null);
  useEffect(() => {
    fetchLink().then(setLinks).catch((e) => setError(String(e)));
    fetchAls().then(setAls).catch((e) => setError(String(e)));
  }, []);
  const [contrast, setContrast] = useState<ContrastResponse | null>(null);
  useEffect(() => {
    fetchContrast().then(setContrast).catch((e) => setError(String(e)));
  }, []);

  const [response, setResponse] = useState<ResponseMatrix | null>(null);
  useEffect(() => {
    fetchResponse().then(setResponse).catch(() => setResponse(null)); // no panel; the rest runs
  }, [level]);

  const [viewing, setViewing] = useState<ViewingResponse | null>(null);
  useEffect(() => {
    fetchViewing().then(setViewing).catch((e) => setError(String(e)));
  }, []);

  const scenario: Scenario = useMemo(
    () => ({ config, lifecycle, durationS, events }),
    [config, lifecycle, durationS, events],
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
      setCursor((c) => Math.min(c + speed, trace.length - 1));
    }, 500);
    return () => clearInterval(id);
  }, [running, speed, trace.length]);

  // Dimming state at the cursor, derived from the event list.
  const dimmingNow = useMemo(() => {
    let d = config.localDimming;
    const t = state?.t ?? 0;
    for (const e of events) {
      if (e.atS <= t && e.action === "set-dimming" && e.value != null) {
        d = !!e.value;
      }
    }
    return d;
  }, [events, state, config.localDimming]);

  const applyGuided = useCallback((g: GuidedScenario) => {
    setActiveScenarioId(g.id);
    writeHash(`#scenario=${g.id}`);
    setConfig(g.scenario.config);
    setLifecycle(g.scenario.lifecycle);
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
  // the learner's own work with the same dials every other mode uses.
  const loadLabStart = useCallback((lab: Lab) => {
    setActiveScenarioId(null);
    setConfig(lab.start.config);
    setLifecycle(lab.start.lifecycle);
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

  const addEventNow = (e: Omit<SimEvent, "atS">) => {
    setEvents((evs) => [...evs, { ...e, atS: state?.t ?? 0 }]);
  };

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const visibleLog = (result?.log ?? []).filter((e) => e.t <= (state?.t ?? 0));
  const isMiniled = config.model === "miniled-32";
  const hubCap = consts[HUB_KEY[config.model]] ?? 90;
  const ports = PORTS[config.model] ?? [];
  const hasSensor = als?.classes.includes(config.model) ?? false;
  const hasSeat = viewing?.model === config.model;
  const nativeContrast = contrast?.classes.find((c) => c.model === config.model)?.nativeContrast;
  const setPort = (port: DownstreamPort, w: number) =>
    setConfig({ ...config, downstreamW: { ...(config.downstreamW ?? {}), [port]: w } });

  return (
    <div className="app dell thermal-app">
      <header>
        <h1>UltraSharp Display Physics</h1>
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
            ? `t+${state.t}s · ${state.on ? "on" : "standby"} · ${state.acPowerW.toFixed(1)} W wall`
            : "—"}
        </span>
        <LevelControl />
        <ThemeToggle />
      </header>

      <div className="an-hero">
        <h2>Brightness → backlight → watts → carbon</h2>
        <p>
          A monitor is a light with a computer attached. Panel power is
          maximum backlight × brightness × how much of the picture is lit —
          and whether that last term matters at all depends on the backlight
          architecture: one edge strip, or 2,000 mini-LED zones. No fans, no
          noise, nothing moving: the silent end of the physics suite, where
          the interesting ledger is lifetime carbon — what it cost to build
          versus what it costs to run.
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
        {/* Left — build panel + scenarios */}
        <div className="thermal-col">
          <div className="an-panel">
            <h2>Panel</h2>
            <div className="btnrow">
              {presets.map((p) => (
                <button
                  key={p.id}
                  className={config.model === p.config.model ? "active" : ""}
                  title={p.blurb}
                  onClick={() => {
                    setConfig(p.config);
                    setActiveScenario(null);
                  }}
                >
                  {p.name}
                </button>
              ))}
            </div>
            <label className="field">
              Brightness {config.brightnessPct}%
              <input
                type="range" min={0} max={100} value={config.brightnessPct}
                onChange={(e) =>
                  setConfig({ ...config, brightnessPct: +e.target.value })
                }
              />
            </label>
            <div className="btnrow">
              {CONTENTS.map((c) => (
                <button
                  key={c}
                  className={config.content === c ? "active" : ""}
                  onClick={() => setConfig({ ...config, content: c })}
                >
                  {c}
                </button>
              ))}
            </div>
            {isMiniled && (
              <label className="field">
                <span>
                  Local dimming{" "}
                  <input
                    type="checkbox"
                    checked={config.localDimming}
                    onChange={(e) =>
                      setConfig({ ...config, localDimming: e.target.checked })
                    }
                  />
                </span>
              </label>
            )}
            {hubCap === 0 && (
              <div className="mini">
                No power to a laptop: the USB-C upstream port carries data
                only (Dell page).
              </div>
            )}
            {hubCap > 0 && <label className="field">
              {hubCap > 90 ? "Thunderbolt 4" : "USB-C"} to laptop {config.hubLaptopW} W
              <input
                type="range" min={0} max={hubCap} step={5} value={Math.min(config.hubLaptopW, hubCap)}
                onChange={(e) =>
                  setConfig({ ...config, hubLaptopW: +e.target.value })
                }
              />
              {hubCap > 90 && (
                <span className="mini">up to {hubCap} W with USB PD's Extended Power Range (Dell page)</span>
              )}
            </label>}
            {ports.map(([port, label, key]) => (
              <label key={port} className="field">
                {label} {config.downstreamW?.[port] ?? 0} W
                <input
                  type="range" min={0} max={consts[key] ?? 15}
                  step={Number.isInteger(consts[key] ?? 15) ? 1 : 0.5}
                  value={config.downstreamW?.[port] ?? 0}
                  onChange={(e) => setPort(port, +e.target.value)}
                />
              </label>
            ))}
            {hasSeat && (
              <label className="field">
                Seat {config.seatCm ?? 70} cm from the screen
                <input
                  type="range" min={30} max={200} step={5}
                  aria-label="Seat distance from the screen, centimetres"
                  value={config.seatCm ?? 70}
                  onChange={(e) =>
                    setConfig({ ...config, seatCm: +e.target.value })
                  }
                />
                <span className="mini badge-estimate">
                  estimate: Dell publishes no contrast-against-angle curve
                </span>
              </label>
            )}
            {!hasSensor && nativeContrast != null && (
              <label className="field">
                Room light {config.ambientLux ?? 300} lux
                <input
                  type="range" min={0} max={2000} step={10}
                  value={config.ambientLux ?? 300}
                  onChange={(e) =>
                    setConfig({ ...config, ambientLux: +e.target.value })
                  }
                />
              </label>
            )}
            {hasSensor && (
              <>
                <label className="field">
                  <span>
                    Auto Brightness{" "}
                    <input
                      type="checkbox"
                      checked={!!config.autoBrightness}
                      onChange={(e) =>
                        setConfig({ ...config, autoBrightness: e.target.checked,
                                    alsRange: config.alsRange ?? "mid",
                                    ambientLux: config.ambientLux ?? 300 })
                      }
                    />
                  </span>
                  <span className="mini badge-estimate">
                    estimate: Dell publishes no Auto Brightness curve
                  </span>
                </label>
                {config.autoBrightness && (
                  <div className="btnrow als-range">
                    {RANGES.map((r) => (
                      <button key={r}
                              className={(config.alsRange ?? "mid") === r ? "active" : ""}
                              onClick={() => setConfig({ ...config, alsRange: r })}>
                        {r}
                      </button>
                    ))}
                  </div>
                )}
                <label className="field">
                  Room light {config.ambientLux ?? 300} lux
                  <input
                    type="range" min={0} max={2000} step={10}
                    value={config.ambientLux ?? 300}
                    onChange={(e) =>
                      setConfig({ ...config, ambientLux: +e.target.value })
                    }
                  />
                </label>
              </>
            )}
            {(result?.validations ?? [])
              .filter((v) => v.level !== "ok")
              .map((v) => (
                <div key={v.ruleId} className={`mini rule-${v.level}`}>
                  {v.message}
                </div>
              ))}
          </div>

          <div className="an-panel">
            <h2>Lifecycle assumptions</h2>
            <label className="field">
              On-hours per day {lifecycle.hoursPerDay}
              <input
                type="range" min={1} max={24} value={lifecycle.hoursPerDay}
                onChange={(e) =>
                  setLifecycle({ ...lifecycle, hoursPerDay: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Service years {lifecycle.serviceYears}
              <input
                type="range" min={1} max={12} value={lifecycle.serviceYears}
                onChange={(e) =>
                  setLifecycle({ ...lifecycle, serviceYears: +e.target.value })
                }
              />
            </label>
            <label className="field">
              Grid intensity {lifecycle.gridKgco2PerKwh.toFixed(2)} kgCO2e/kWh
              <input
                type="range" min={0.05} max={1.0} step={0.05}
                value={lifecycle.gridKgco2PerKwh}
                onChange={(e) =>
                  setLifecycle({
                    ...lifecycle,
                    gridKgco2PerKwh: +e.target.value,
                  })
                }
              />
              <span className="mini">estimate — set your region's figure</span>
            </label>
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

        {/* Center — monitor + playback + log */}
        <div className="thermal-col thermal-center">
          <div className="an-card">
            {error && <div className="mini an-error">{error}</div>}
            {anatomy && (
              <MonitorView
                anatomy={anatomy}
                state={state}
                model={config.model}
                isMiniled={isMiniled}
                dimming={dimmingNow}
                zoneFloor={zoneFloor}
                selected={regionId}
                onSelect={setRegionId}
                viewing={viewing}
              />
            )}
            {isMiniled && hdrWindow && (
              <HdrWindowChart data={hdrWindow} state={state} dimming={dimmingNow} />
            )}
            {contrast && (
              <ContrastChart data={contrast} model={config.model} state={state} />
            )}
            {links[config.model] && <InputsStrip data={links[config.model]} />}
            {response?.model === config.model && <ResponseMatrixPanel data={response} />}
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
              twin="PhysicsDisplay"
              scenarioId={activeScenarioId}
              scenario={scenario}
              trace={trace}
              cursor={cursor}
              sel={regionId}
              level={level}
              notice={shared.notice}
            />
            <div className="btnrow">
              <button onClick={() => addEventNow({ action: "standby" })}>
                Sleep now
              </button>
              <button onClick={() => addEventNow({ action: "wake" })}>
                Wake
              </button>
              {hubCap > 0 && (
                <button onClick={() => addEventNow({ action: "hub-plug", value: Math.min(90, hubCap) })}>
                  Dock a laptop ({Math.min(90, hubCap)} W)
                </button>
              )}
              {hubCap > 90 && (
                <button onClick={() => addEventNow({ action: "hub-plug", value: hubCap })}>
                  Dock a laptop ({hubCap} W)
                </button>
              )}
              {hubCap > 0 && (
                <button onClick={() => addEventNow({ action: "hub-unplug" })}>
                  Undock
                </button>
              )}
            </div>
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
              {visibleLog.slice(-10).map((e, i) => (
                <div key={i} className={`mini log-${e.severity}`}>
                  t+{e.t}s — {e.message}
                </div>
              ))}
            </div>
          </div>

          <div className="mini footnote">
            What we don't model: panel aging and LED lumen depreciation,
            per-zone halo/blooming optics, pixel-level content (profiles
            stand in for real frames), how long an HDR peak can be held before heat
            pulls it down, Auto Color Temp (it moves the white
            point, not the watts), the refresh rate's cost in the scaler, and
            disposal logistics beyond the PCF end-of-life figure. The ambient
            light sensor's lux-to-brightness law and its 2 s lag are
            estimates: Dell publishes no curve. Contrast in a lit room counts
            scattered room light only, not a lamp's mirror image on the
            screen, and the screen's 1% reflectance is an estimate shown with
            a 0.5% to 2% band: Dell lists none. Backlight maxima are
            estimates sized against Dell's published operating figures
            (25.9 W for the U2723QE, 68.3 W for the UP3221Q, 39.5 W for the
            U4025QW, 25.4 W for the U2725QE, 23.9 W for the U2724D, 31 W for the S3425DW); embodied carbon comes from Dell
            PCF datasheets for the nearest class, not the exact model. Every
            class is modeled as fanless. On the curved VA class the edge's
            viewing angle is exact, but contrast against angle is a
            one-number estimate, the same in every direction; a VA panel's
            shift of mid-greys off axis, its response time and the load of
            its speakers are left out, and its two USB-A port wattages are
            estimates. The
            portfolio-wide version of the carbon ledger is the Circular
            Design spec (DellCircularDesign/initial_spec.md).
          </div>
        </div>

        {/* Right — instruments + chart */}
        <div className="thermal-col">
          <Instruments
            state={state}
            summary={result?.summary ?? null}
            explains={explains}
            explainOn={explainOn}
            nativeContrast={nativeContrast}
          />
          <StripChart trace={trace} cursor={cursor} />
        </div>
      </div>
    </div>
  );
}
