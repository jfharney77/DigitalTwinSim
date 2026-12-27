import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  fetchAnatomy,
  fetchLightpath,
  fetchScenarios,
  fetchTour,
  fetchCounterfactual,
  fetchDiagnosis,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DiagnosisPanel } from "./components/DiagnosisPanel";
import { RingLockPanel } from "./components/RingLockPanel";
import { LightpathView } from "./components/LightpathView";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import type { Counterfactual } from "./types";
import { LightpathControls } from "./components/LightpathControls";
import { LightpathCounters } from "./components/LightpathCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  DiagnosisResponse,
  SwitchAnatomy,
  LightState,
  Scenario,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "fabric" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "fabric";
}

const PAGE_HASH: Record<Page, string> = {
  fabric: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  compare: "compare",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

const HEALTHY = "healthy";
// TI-067: the fault-finding scenario and the cause it starts with.
const HUNT = "one-port-dark";
const DEFAULT_CAUSE = "connector";
// DCI-238: the scenario that moves the package's temperature; nothing fails.
const THERMAL = "thermal";

// The hash that names a trace.
function scenarioHash(scenario: string, cause: string): string {
  if (scenario === HEALTHY) return "";
  const c = scenario === HUNT && cause !== DEFAULT_CAUSE ? `&cause=${cause}` : "";
  return `scenario=${scenario}${c}`;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> picks the trace. They compose with "&" in any order
// (#scenario=laser-source-fails&phase=servicecall). All of them fall through
// pageFromHash() and land on the default page.
function simHash(): {
  scenario: string;
  cause: string;
  step: number | null;
  phase: string | null;
} {
  const out = {
    scenario: HEALTHY,
    cause: DEFAULT_CAUSE,
    step: null as number | null,
    phase: null as string | null,
  };
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(scenario|cause|step|phase)=([a-z0-9_-]+)$/i);
    if (!m) continue;
    if (m[1] === "scenario") out.scenario = m[2];
    else if (m[1] === "cause") out.cause = m[2];
    else if (m[1] === "step" && /^\d+$/.test(m[2])) out.step = Number(m[2]);
    else if (m[1] === "phase") out.phase = m[2];
  }
  return out;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = simHash();
  if (step !== null) return Math.min(step, states.length - 1);
  if (phase !== null) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace is playing: the happy path, or a failure scenario. The hash
  // is the source of truth (the picker only rewrites it), so a scenario is
  // always a link somebody can share.
  const [scenario, setScenario] = useState<string>(() => simHash().scenario);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [cause, setCause] = useState<string>(() => simHash().cause);
  const causeRef = useRef(cause);
  causeRef.current = cause;
  const [diagnosis, setDiagnosis] = useState<DiagnosisResponse | null>(null);
  const hunting = scenario === HUNT;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page from another page keeps the scenario
    // that was playing: its link is put back in the address bar.
    const want =
      page === "fabric" && scenarioRef.current !== HEALTHY
        ? scenarioHash(scenarioRef.current, causeRef.current)
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? page === "fabric"
        ? /(^#|&)scenario=/.test(h)
        : h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|compare)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<SwitchAnatomy | null>(null);
  const [trace, setTrace] = useState<LightState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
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
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<LightState[]>([]);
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
    // Only the hunt takes a cause, and its default is sent as none.
    const sent = scenario === HUNT && cause !== DEFAULT_CAUSE ? cause : "";
    Promise.all([fetchAnatomy(), fetchLightpath(scenario, sent), fetchScenarios()])
      .then(([an, po, sc]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic);
        setIntro({ title: po.introTitle, body: po.intro });
        setScenarios(sc);
        setError(null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        // A scenario id the backend does not know (a mistyped deep link):
        // say so and fall back to the happy path.
        if (sent && String(e).includes("404")) {
          setNotice(`There is no cause called "${sent}". Showing the first one.`);
          setCause(DEFAULT_CAUSE);
          return;
        }
        if (scenario !== HEALTHY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${scenario}". Showing the happy path.`);
          setScenario(HEALTHY);
          return;
        }
        setError(String(e));
      });
  }, [level, scenario, cause]);

  useEffect(() => {
    if (!hunting) return;
    fetchDiagnosis()
      .then(setDiagnosis)
      .catch((e) => setError(String(e)));
  }, [level, hunting]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  // The counterfactual's map is fetched the first time the side-by-side
  // view opens (and again on a level change). It carries no trace: both
  // panes read the one cursor below.
  const [cf, setCf] = useState<Counterfactual | null>(null);
  const cfWanted = page === "compare" || cf !== null;
  useEffect(() => {
    if (!cfWanted) return;
    fetchCounterfactual()
      .then(setCf)
      .catch((e) => setError(String(e)));
  }, [level, cfWanted]);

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
      // Linger on long stages (the sub-assembly fault) so their real-world cost
      // is visible.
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
      setPage(pageFromHash());
      // A scenario change resets the cursor and lets the fetch above apply
      // any #step=/#phase= that came with it.
      const { scenario: wanted, cause: wantedCause } = simHash();
      const onSim = !/^#(anatomy|components|usecases|tour|compare)/.test(
        window.location.hash,
      );
      if (
        onSim &&
        (wanted !== scenarioRef.current ||
          (wanted === HUNT && wantedCause !== causeRef.current))
      ) {
        stop();
        setNotice(null);
        setCursor(0);
        hashApplied.current = false;
        setScenario(wanted);
        setCause(wantedCause);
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

  // The guided tour narrates the happy path only.
  useEffect(() => {
    if (page === "tour" && scenario !== HEALTHY) {
      stop();
      setCursor(0);
      setScenario(HEALTHY);
    }
  }, [page, scenario, stop]);

  const pickScenario = useCallback((id: string) => {
    window.location.hash = scenarioHash(id, DEFAULT_CAUSE);
  }, []);
  const pickCause = useCallback((id: string) => {
    window.location.hash = scenarioHash(HUNT, id);
  }, []);
  const activeScenario = scenarios.find((s) => s.id === scenario) ?? null;
  const failing = scenario !== HEALTHY;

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
        <h1>NVIDIA co-packaged optics switch</h1>
        <nav className="nav">
          <button
            className={page === "fabric" || page === "compare" ? "active" : ""}
            onClick={() => setPage("fabric")}
          >
            Light path
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the switch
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
        {(page === "fabric" || page === "compare") && (
          <span className="sub">
            {state ? state.label : "—"}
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
              // LightpathView draws 105 x 79: the map plus margins and labels.
              stageAspect={105 / 79}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the light-path page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <LightpathView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  state={state}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Light-path trace: <strong>{state.label}</strong> ·
                      pluggable transceivers {state.pluggableTransceivers}{" "}
                      (pluggable build: {state.cfPluggableTransceivers}) ·
                      ports up {state.portsUp}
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

      {(page === "fabric" || page === "compare") && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="poweron-tour-link ring-link"
              onClick={() => pickScenario(scenario === THERMAL ? HEALTHY : THERMAL)}
            >
              {scenario === THERMAL ? "Back to the light path" : "Why liquid?"}
            </button>{" "}
            <button
              className="poweron-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "fabric" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {notice && <div className="mini an-error scenario-notice">{notice}</div>}
              {anatomy && page === "compare" && cf && (
                <CompareView
                  stepIndex={cursor}
                  stepCount={trace.length}
                  stepLabel={state?.label}
                  note={cf.note}
                  selected={regionId}
                  left={{
                    title: cf.baseTitle,
                    regions: anatomy.regions,
                    map: (
                      <LightpathView
                        anatomy={anatomy}
                        active={new Set(state?.activeRegions ?? [])}
                        selected={regionId}
                        onSelect={setRegionId}
                        state={state}
                        overlay={
                          <DiffOutline
                            regions={anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                  right={{
                    title: cf.title,
                    regions: cf.anatomy.regions,
                    map: (
                      <LightpathView
                        anatomy={cf.anatomy}
                        active={counterfactualActive(state?.activeRegions ?? [], cf.litWith)}
                        selected={regionId}
                        onSelect={setRegionId}
                        captions={cf.captions}
                        overlay={
                          <DiffOutline
                            regions={cf.anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                />
              )}
              {anatomy && page !== "compare" && (
                <LightpathView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {failing && activeScenario && activeScenario.sources.length > 0 && (
                <div className="mini an-hint scenario-sources">
                  {scenario === THERMAL
                    ? "The model behind this trace was built from:"
                    : "How this failure behaves is drawn from:"}{" "}
                  {activeScenario.sources.map((src, i) => (
                    <span key={src.url}>
                      {i > 0 ? "; " : ""}
                      <a href={src.url} target="_blank" rel="noreferrer">
                        {src.label}
                      </a>
                    </span>
                  ))}
                  .{" "}
                  {scenario === THERMAL
                    ? "The package, the lock speed and the timings are this twin's estimates."
                    : hunting
                    ? "The procedure, the port drawn and the timings are this twin's reading."
                    : "Timings, and what the ports do while the module is out, are this twin's reading."}
                </div>
              )}
              {hunting && diagnosis && (
                <DiagnosisPanel diagnosis={diagnosis} cause={cause} stepIndex={cursor} />
              )}
              {scenario === THERMAL && <RingLockPanel />}
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {hunting ? (
                <div className="mini an-hint">
                  Highlighted blocks are where the technician is working, not
                  where the fault is. The ASIC package and the liquid loop
                  never light: nothing in this procedure opens the box.
                </div>
              ) : scenario === THERMAL ? (
                <div className="mini an-hint">
                  Highlighted blocks are the parts whose temperature is moving:
                  the ASIC, the optical sub-assemblies that hold the rings, and
                  the liquid loop when the supply moves too.
                </div>
              ) : failing ? (
                <div className="mini an-hint">
                  Highlighted blocks are the parts this step involves. In
                  this scenario they stay on the faceplate side of the map:
                  the laser modules, the fibre behind them and the
                  connectors. The ASIC package and the liquid loop never
                  light, because the repair never reaches them.
                </div>
              ) : (
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step.
                The trace follows one bit from the ASIC to the faceplate.
                Watch the transceiver row in the telemetry: it reads 0 for
                this switch and 72 for the pluggable build on every step. The
                dashed blocks light only when a step compares the two: the
                board trace on the electrical hop, the cages where the
                modules would stand. Click a block to pin what it is; the
                full map lives under Inside the switch.
              </div>
              )}
            </div>
          </div>

          <aside className="controls">
            <LightpathControls
              scenarios={scenarios}
              scenario={scenario}
              onScenario={pickScenario}
              causes={hunting ? (diagnosis?.causes ?? []) : []}
              cause={cause}
              onCause={pickCause}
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
            <LightpathCounters
              viz={viz}
              trace={trace}
              state={state}
              arithmetic={arithmetic}
              stepIndex={cursor}
              stepCount={trace.length}
              failing={failing}
              hunt={
                hunting
                  ? { verdict: diagnosis?.causes.find((c) => c.id === cause)?.verdict ?? "" }
                  : undefined
              }
              note={activeScenario?.telemetryNote ?? ""}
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
                {arithmetic && (
                  <p className="mini blast-legend">
                    Ports one failure takes: {arithmetic.portsPerEls} dark (laser) ·{" "}
                    {arithmetic.portsPerSubAssembly} crossed (engine) ·{" "}
                    {arithmetic.portsPerModule} (pluggable). The 144 ticks are the ports, grouped
                    by laser module; which ports sit behind which part is this twin's reading.
                  </p>
                )}
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
