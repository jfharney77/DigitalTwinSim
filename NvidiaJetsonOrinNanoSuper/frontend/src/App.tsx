import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchDecode, fetchPowerMode, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { KitView } from "./components/KitView";
import { RateRoof } from "./components/RateRoof";
import { DecodeSplit } from "./components/DecodeSplit";
import { ModeControls } from "./components/ModeControls";
import { PowerCounters } from "./components/PowerCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  DecodeReport,
  ModeState,
  KitAnatomy,
  PowerMode,
  RateRoof as Roof,
  Scenario,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

const HEALTHY = "healthy";
const MODEL_DOES_NOT_FIT = "model-does-not-fit";

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> picks the trace. They compose with "&" in any order
// (#scenario=model-does-not-fit&phase=retry). All of them fall through
// pageFromHash() and land on the default page.
function simHash(): { scenario: string; step: number | null; phase: string | null } {
  const out = { scenario: HEALTHY, step: null as number | null, phase: null as string | null };
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(scenario|step|phase)=([a-z0-9_-]+)$/i);
    if (!m) continue;
    if (m[1] === "scenario") out.scenario = m[2];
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
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<KitAnatomy | null>(null);
  const [trace, setTrace] = useState<ModeState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  // The mode table the response carries: the map draws each row's caps.
  const [modes, setModes] = useState<PowerMode[]>([]);
  // Memory ceiling against GPU-clock line; the healthy session only.
  const [roof, setRoof] = useState<Roof | null>(null);
  const [decode, setDecode] = useState<DecodeReport | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  // Which trace is playing: the healthy session, or the failure scenario.
  // The hash is the source of truth (the picker only rewrites it), so a
  // scenario is always a link.
  const [scenario, setScenario] = useState<string>(() => simHash().scenario);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(6);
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
  const traceRef = useRef<ModeState[]>([]);
  traceRef.current = trace;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;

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
    let stale = false;
    Promise.all([fetchAnatomy(), fetchPowerMode(scenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        if (stale) return;
        setError(null);
        setScenarios(sc);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setModes(po.modes);
        setRoof(po.rateRoof);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        if (stale) return;
        // A scenario id the backend does not know (a mistyped deep link):
        // say so and show the healthy session, not a dead page.
        if (scenario !== HEALTHY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${scenario}". Showing the healthy session.`);
          setScenario(HEALTHY);
          window.location.hash = "";
          return;
        }
        setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, scenario]);

  // Where a token's time goes (DCI-343), drawn under the healthy session.
  // It is its own request, so the trace's request is the one it always was.
  useEffect(() => {
    let stale = false;
    fetchDecode()
      .then((d) => {
        if (!stale) setDecode(d);
      })
      .catch(() => {
        if (!stale) setDecode(null);
      });
    return () => {
      stale = true;
    };
  }, [level]);

  // The guided tour narrates the healthy trace and drives this same cursor.
  useEffect(() => {
    if (page === "tour" && scenario !== HEALTHY) {
      stop();
      setCursor(0);
      setTrace([]);
      setScenario(HEALTHY);
    }
  }, [page, scenario, stop]);

  const pickScenario = useCallback((id: string) => {
    setNotice(null);
    window.location.hash = id === HEALTHY ? "" : `scenario=${id}`;
  }, []);
  const activeScenario = scenarios.find((s) => s.id === scenario) ?? null;
  const failing = scenario !== HEALTHY;

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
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
      // Linger on the expensive step (the thermal steady state) so its
      // cost is visible.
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
      if (pageFromHash() === "day") {
        // A scenario change resets the cursor and lets the fetch apply the
        // rest of the hash against the new trace.
        const wanted = simHash().scenario;
        if (wanted !== scenarioRef.current) {
          stop();
          setCursor(0);
          setTrace([]);
          hashApplied.current = false;
          setScenario(wanted);
          return;
        }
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
        <h1>NVIDIA Jetson Orin Nano Super</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            Two power modes
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The kit and its table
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
        {page === "day" && (
          <span className="sub">
            {state
              ? `${state.label} · hardware changed ${state.hardwareChanged}`
              : "—"}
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
              // KitView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the trace page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <KitView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Power-mode trace: <strong>{state.label}</strong> ·{" "}
                      {state.powerMode} mode · module{" "}
                      {state.moduleWatts.toFixed(1)} W of{" "}
                      {state.modeBudgetWatts.toFixed(0)} W · over budget{" "}
                      {state.wattsOverModeBudget.toFixed(0)} W · hardware
                      changed {state.hardwareChanged} · settings changed{" "}
                      {state.settingsChanged} ·{" "}
                      {state.tokensPerSecond > 0
                        ? `${state.tokensPerSecond.toFixed(1)} tokens/s`
                        : "not generating"}{" "}
                      (watts illustrative)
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

      {page === "day" && (
        <>
          <div className="an-hero">
            {/* A failure scenario brings its own heading and paragraph. */}
            <h2>{(failing && activeScenario?.introTitle) || (intro?.title ?? "")}</h2>
            <p>{(failing && activeScenario?.intro) || (intro?.body ?? "")}</p>
            <button
              className="primary day-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {notice && <div className="mini an-error scenario-notice">{notice}</div>}
              {anatomy && (
                <KitView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state}
                  modes={modes}
                />
              )}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {!failing && roof && <RateRoof roof={roof} />}
              {!failing && decode && <DecodeSplit report={decode} state={state} />}
              {scenario === "fan-stops" ? (
                <div className="mini an-hint">
                  Highlighted blocks are what is in use at this step. The
                  lit row of the power-mode table stays the 25 W row until
                  the last step, and the bar beside the module never passes
                  its rim: the budget is kept throughout. What moves is the
                  junction temperature in the telemetry, which no row of
                  the table reads. Click a block to pin what it is. Every
                  temperature, time and watt in this scenario is
                  illustrative; the 99 C trip point is NVIDIA&rsquo;s.
                </div>
              ) : failing ? (
                <div className="mini an-hint">
                  Highlighted blocks are what is in use at this step. On the
                  left, the lit row of the power-mode table changes between
                  the two attempts. On the right, the memory block is the
                  same 8 GB both times. Click a block to pin what it is.
                  The bars in each row are its clock caps from NVIDIA's
                  table, and the bar beside the module stacks its watts
                  against the row's budget. The split between CPU, GPU,
                  memory and the rest of the SoC is illustrative: NVIDIA
                  publishes the budgets, not the split.
                </div>
              ) : (
                <div className="mini an-hint">
                  Highlighted blocks are what is in use at this step. On the
                  left, one row of the power-mode table is lit, and the dashed
                  line carries its clock caps across to the module. On the
                  right, watch that the lit hardware is the same at 15 W and at
                  25 W. Hardware changed and over-budget watts stay at zero;
                  settings changed, the rate, the temperature and tokens per
                  joule are what move. Click a block to pin what it is.
                  The three bars in each row are its clock caps from
                  NVIDIA's table, each drawn against the largest cap in its
                  column: the 25 W row's CPU bar is shorter than the 15 W
                  row's, and its GPU and memory bars are longer. MAXN SUPER
                  has no budget; its bars are the table's figures, and the
                  file nvpmodel reads leaves that row uncapped. The bar
                  beside the module stacks its watts up to the row's budget,
                  with the unused part hatched. The split between CPU, GPU,
                  memory and the rest of the SoC is illustrative: NVIDIA
                  publishes the budgets, not the split.
                </div>
              )}
              {failing && activeScenario && activeScenario.sources.length > 0 && (
                <div className="mini an-hint scenario-sources">
                  Sources for this scenario:{" "}
                  {activeScenario.sources.map((src, i) => (
                    <span key={src.url}>
                      {i > 0 && " · "}
                      <a href={src.url} target="_blank" rel="noreferrer">
                        {src.label}
                      </a>
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          <aside className="controls">
            <ModeControls
              scenarios={scenarios}
              scenario={scenario}
              onScenario={pickScenario}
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
            <PowerCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              failing={failing}
              memoryRows={scenario === MODEL_DOES_NOT_FIT}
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
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
