import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchAnatomy,
  fetchDrift,
  fetchIntent,
  fetchMapNotes,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { FabricView } from "./components/FabricView";
import { DriftTables, FabricTables } from "./components/FabricTables";
import { IntentControls } from "./components/IntentControls";
import { DriftCounters, IntentCounters } from "./components/IntentCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  DriftPolicy,
  DriftState,
  FabricAnatomy,
  IntentInfo,
  IntentState,
  MapNotes,
  ScenarioInfo,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "intent" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "intent";
}

const PAGE_HASH: Record<Page, string> = {
  intent: "",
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
const HAND_FIX = "hand-fix-at-night";
const POLICIES: DriftPolicy[] = ["overwrite", "adopt", "flag"];

function hashParam(name: string): string | null {
  const m = window.location.hash.match(
    new RegExp(`(?:^#|&)${name}=([a-z0-9_-]+)(?:&|$)`, "i"),
  );
  return m ? m[1] : null;
}

// Which trace the hash asks for: #scenario=<id>&policy=<id>.
function choiceFromHash(): { scenario: string; policy: DriftPolicy } {
  const policy = hashParam("policy") as DriftPolicy | null;
  return {
    scenario: hashParam("scenario") ?? HEALTHY,
    policy: policy && POLICIES.includes(policy) ? policy : "overwrite",
  };
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const step = hashParam("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = hashParam("phase");
  if (phase) {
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

  const [anatomy, setAnatomy] = useState<FabricAnatomy | null>(null);
  const [trace, setTrace] = useState<IntentState[]>([]);
  const [intent, setIntent] = useState<IntentInfo | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [choice, setChoice] = useState(choiceFromHash);
  const [drift, setDrift] = useState<DriftState[]>([]);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [mapNotes, setMapNotes] = useState<MapNotes | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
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
  const scenario = choice.scenario === HAND_FIX ? HAND_FIX : HEALTHY;
  const drifting = scenario === HAND_FIX;
  // The trace playback walks: the first build, or the hand-fix scenario.
  const steps: { phase: string; cycleCost: number }[] = drifting ? drift : trace;
  const traceRef = useRef<{ phase: string }[]>([]);
  traceRef.current = steps;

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
    Promise.all([fetchAnatomy(), fetchIntent()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntent(po.intent);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current && !window.location.hash.includes("scenario=")) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  // The words on the map's reading marks (DCI-351). The marks are drawn from
  // the trace whether or not these have arrived.
  useEffect(() => {
    fetchMapNotes()
      .then(setMapNotes)
      .catch((e) => setError(String(e)));
  }, [level]);

  // The hand-fix trace, fetched when the hash asks for it.
  useEffect(() => {
    if (!drifting) return;
    fetchDrift(scenario, choice.policy)
      .then((r) => {
        setDrift(r.trace);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(r.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, drifting, scenario, choice.policy]);

  useEffect(() => {
    if (choice.scenario !== HEALTHY && choice.scenario !== HAND_FIX) {
      setError(`Unknown scenario "${choice.scenario}". Showing the first build.`);
    }
  }, [choice.scenario]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  // The tour page always reads the first build (its hash names no scenario).
  const state = trace[Math.min(cursor, trace.length - 1)] ?? null;
  const driftState = drifting ? (drift[Math.min(cursor, drift.length - 1)] ?? null) : null;
  const shown = drifting ? driftState : state;
  const done = cursor >= steps.length - 1 && steps.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || steps.length === 0) return;
    setCursor((c) => (c >= steps.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the first cabling validation) so their
      // real-world cost is visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= steps.length - 1) {
          stop();
          return steps.length - 1;
        }
        dwell.current = Math.min(steps[next]?.cycleCost ?? 1, MAX_DWELL);
        return next;
      });
    };
    const ms = Math.max(40, 600 / speedRef.current);
    timer.current = window.setInterval(tick, ms);
  }, [steps, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, steps.length - 1));
  }, [steps, stop]);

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
      const next = choiceFromHash();
      setChoice((prev) => {
        if (prev.scenario !== next.scenario) {
          stop();
          setCursor(0);
        }
        return next;
      });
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

  // The configuration derived for the selected switch, once the trace has
  // reached the step that derives it.
  const selectedConfig =
    !drifting && regionId && intent && state && state.configLinesDerived > 0
      ? (intent.configs[regionId] ?? null)
      : null;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  const chooseTrace = (id: string, policy: DriftPolicy) => {
    stop();
    setError(null);
    window.location.hash = id === HEALTHY ? "" : `scenario=${id}&policy=${policy}`;
  };
  const scenarioInfo = scenarios.find((s) => s.id === scenario) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>SmartFabric Manager for SONiC</h1>
        <nav className="nav">
          <button
            className={page === "intent" ? "active" : ""}
            onClick={() => setPage("intent")}
          >
            One intent
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The manager and the fabric
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Capabilities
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
        {page === "intent" && (
          <span className="sub">
            {shown ? shown.label : "—"}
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
              // FabricView draws 105 x 79: the map plus margins and labels.
              stageAspect={105 / 79}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the intent page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <FabricView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  links={state?.links}
                  reading={
                    state
                      ? { status: state.validationStatus, notes: mapNotes }
                      : undefined
                  }
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Intent trace: <strong>{state.label}</strong> · lines
                      derived {state.configLinesDerived} · pushed{" "}
                      {state.configLinesPushed} · links mismatched by the
                      manager's reading {state.linksMismatched ?? "—"} · on
                      the cables {state.linksActuallyMiscabled} · switches
                      configured by hand {state.switchesConfiguredByHand} ·
                      miscabled links carrying traffic{" "}
                      {state.miscabledLinksCarryingTraffic}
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

      {page === "intent" && (
        <>
          <div className="an-hero">
            <h2>{drifting ? (scenarioInfo?.name ?? "") : (intro?.title ?? "")}</h2>
            <p>{drifting ? (scenarioInfo?.summary ?? "") : (intro?.body ?? "")}</p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <FabricView
                  anatomy={anatomy}
                  active={new Set(shown?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  links={shown?.links}
                  reading={
                    shown
                      ? {
                          // The hand-fix scenario starts from a validated fabric.
                          status: drifting ? null : (state?.validationStatus ?? null),
                          notes: mapNotes,
                        }
                      : undefined
                  }
                  port={
                    driftState
                      ? { link: driftState.portLink, state: driftState.portState }
                      : undefined
                  }
                />
              )}
              {shown && (
                <div className="poweron-desc">
                  <strong>{shown.label}.</strong> {shown.description}
                </div>
              )}
              {!drifting && state && <FabricTables state={state} />}
              {driftState && <DriftTables state={driftState} />}
              {!drifting && (
                <TraceViz
                  viz={viz}
                  trace={trace}
                  cursor={cursor}
                  onCursor={(i) => {
                    stop();
                    setCursor(i);
                  }}
                />
              )}
              {state && !drifting && state.validationStatus === "stale" && mapNotes && (
                <div className="mini reading-stale-note">{mapNotes.staleDetail}</div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step. The
                column on the left is the manager; the dashed green lines are
                the management network, its only road to a switch. The lines
                between leaves and spines are the cables, drawn where they
                really are. A grey cable has not been read by the manager, a
                green one was read and matches the blueprint, a dashed red
                one was read and does not, and a pink one is carrying
                traffic. Until the validation step the two crossed cables
                look like any other, which is the operator's position too.
                Click a switch to read the configuration derived for it; the
                full map lives under The manager and the fabric.
                {mapNotes && ` ${mapNotes.hint}`}
                {drifting &&
                  " In this scenario the cable from leaf 2 to spine 1 is drawn amber while its port flaps and dashed red while the port is shut."}
              </div>
            </div>
          </div>

          <aside className="controls">
            <IntentControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={shown?.label ?? "—"}
              scenarios={scenarios}
              scenario={scenario}
              policy={choice.policy}
              onChoose={chooseTrace}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            {drifting ? (
              <DriftCounters
                state={driftState}
                stepIndex={Math.min(cursor, drift.length - 1)}
                stepCount={drift.length}
                note={scenarioInfo?.note ?? ""}
              />
            ) : (
              <IntentCounters
                state={state}
                stepIndex={cursor}
                stepCount={trace.length}
              />
            )}
            {drifting && scenarioInfo && scenarioInfo.sources.length > 0 && (
              <section className="an-panel">
                <h2>Sources</h2>
                {scenarioInfo.sources.map((src) => (
                  <div className="mini" key={src.url}>
                    <a href={src.url} target="_blank" rel="noreferrer">
                      {src.label}
                    </a>
                  </div>
                ))}
              </section>
            )}
            {selectedRegion && (
              <section className="an-panel">
                <h2>{selectedRegion.label}</h2>
                <p className="an-desc">{selectedRegion.description}</p>
                {selectedConfig && (
                  <>
                    <div className="mini">
                      Derived for this switch from the intent ({selectedConfig.length}{" "}
                      lines, illustrative pseudo-configuration):
                    </div>
                    <pre className="fabric-config">{selectedConfig.join("\n")}</pre>
                  </>
                )}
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
