import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchAssemble,
  fetchScenarios,
  fetchTour,
} from "./api";
import type { ScenarioInfo } from "./types";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { GhostLegend, TrayView } from "./components/TrayView";
import { IsoMap } from "./components/IsoMap";
import { IsoSwitch, hasDepth, useIsoMode } from "@twinsim/twin-ui";
import { AssembleControls } from "./components/AssembleControls";
import { AssembleCounters } from "./components/AssembleCounters";
import { FaultComparison } from "./components/FaultComparison";
import { WearBudget } from "./components/WearBudget";
import { SparesPanel } from "./components/SparesPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Arithmetic, AssembleState, FaultRow, TrayAnatomy, WearBudget as Wear } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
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

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
// All of them fall through pageFromHash() and land on the trace page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [DEFAULT_SCENARIO, "module-not-seated", "midplane-fault"];

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) {
      // Coming back to the trace page keeps a chosen failure scenario in
      // the address bar, so the link stays shareable.
      window.location.hash =
        page === "poweron" && scenario !== DEFAULT_SCENARIO
          ? `scenario=${scenario}`
          : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<TrayAnatomy | null>(null);
  const [trace, setTrace] = useState<AssembleState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
  const [comparison, setComparison] = useState<{ rows: FaultRow[]; note?: string } | null>(
    null,
  );
  const [wear, setWear] = useState<Wear | null>(null);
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
  const iso = useIsoMode(anatomy ? hasDepth(anatomy.regions) : false);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<AssembleState[]>([]);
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
    let stale = false;
    Promise.all([fetchAnatomy(), fetchAssemble(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic ?? null);
        setWear(po.wear ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setComparison(
          po.comparison ? { rows: po.comparison, note: po.comparisonNote } : null,
        );
        if (appliedFor.current !== liveScenario) {
          // Once per scenario: a reading-level refetch must not yank the
          // cursor back, but a new scenario is a new trace and starts from
          // the hash's step, or from zero.
          const start = initialStepFromHash(po.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(start ?? 0);
          } else if (start !== null) {
            setCursor(start);
          }
          appliedFor.current = liveScenario;
          loadedOnce.current = true;
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, liveScenario, stop]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the default trace still plays
  }, [level]);

  // The picker: a new scenario is a new trace, so playback stops and the
  // cursor returns to the first step (the fetch effect above does both).
  const chooseScenario = useCallback((id: string) => {
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO
        ? window.location.pathname + window.location.search
        : `#scenario=${id}`,
    );
    appliedFor.current = null;
    setScenario(id);
  }, []);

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
      // Linger on long stages (verifying every mate) so their
      // real-world cost is visible.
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
      if (pageFromHash() === "poweron") {
        const nextScenario = scenarioFromHash();
        if (nextScenario !== scenarioRef.current) {
          // A different trace: the fetch effect places the cursor once it
          // has the right steps to place it in.
          appliedFor.current = null;
          setScenario(nextScenario);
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
        <h1>NVIDIA Vera Rubin NVL72 · compute tray</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Assembly
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the tray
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
        {page === "poweron" && (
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
              // TrayView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the assembly page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) =>
                iso.mode === "iso" ? (
                  <IsoMap
                    anatomy={anatomy}
                    active={stage.lit}
                    selected={regionId}
                    onSelect={(id) => {
                      setRegionId(id);
                      if (id) stage.onRegionClick(id);
                    }}
                    camera={stage.viewBox}
                    exploded={iso.exploded}
                    // The tour's layer peel lifts a layer away here, where
                    // the top-down map can only fade it.
                    peeled={(id) => stage.regionLook(id).opacity < 1}
                  />
                ) : (
                <TrayView
                    anatomy={anatomy}
                    active={stage.lit}
                    mated={new Set(state?.matedConnections ?? [])}
                    selected={regionId}
                    onSelect={(id) => {
                      setRegionId(id);
                      if (id) stage.onRegionClick(id);
                    }}
                    camera={stage.viewBox}
                    regionLook={stage.regionLook}
                    ghosts={state?.cfGhosts}
                    disturbedGhosts={state?.cfGhostsDisturbed}
                    unverified={state?.unverifiedMates ? new Set(state.unverifiedMates) : undefined}
                    remade={(state?.matesDisturbed ?? 0) > 0}
                  />
                )
              }
              aside={
                <>
                  {hasDepth(anatomy.regions) && (
                    <IsoSwitch
                      mode={iso.mode}
                      onMode={iso.setMode}
                      exploded={iso.exploded}
                      onExploded={iso.setExploded}
                    />
                  )}
                  {state?.cfGhosts && iso.mode !== "iso" && <GhostLegend />}
                  {state && (
                    <p className="tour-trace">
                      Assembly trace: <strong>{state.label}</strong> · blind mates
                      inside the tray {state.internalMates} · cables inside
                      the tray {state.internalCablesInTray} · same modules,
                      cabled {state.cfInternalCables}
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

      {page === "poweron" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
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
                <TrayView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  mated={new Set(state?.matedConnections ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  ghosts={state?.cfGhosts}
                  disturbedGhosts={state?.cfGhostsDisturbed}
                  unverified={state?.unverifiedMates ? new Set(state.unverifiedMates) : undefined}
                  remade={(state?.matesDisturbed ?? 0) > 0}
                />
              )}
              {anatomy && state?.cfGhosts && <GhostLegend />}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {comparison && (
                <FaultComparison rows={comparison.rows} note={comparison.note} />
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
              {wear && <WearBudget wear={wear} state={state} />}
              <SparesPanel />
              <div className="mini an-hint">
                Highlighted blocks are the parts being worked on at this step.
                The outline is the tray. The small marks where a module
                meets the manifold and midplane assembly are blind mates,
                two per module, one for signals and one for liquid, and
                they fill in as the trace makes them. Lines that leave the
                outline are the tray's edge: rack mates at the rear, and at
                the front the network cables, drawn in their own colour
                because they are real cables. Watch the counters: blind
                mates climbs
                {arithmetic ? ` to ${arithmetic.internalMates}` : ""}, cables
                inside the tray stays at zero, and the cabled count for the
                same modules climbs
                {arithmetic
                  ? ` to ${arithmetic.cfCables} cables and ${arithmetic.cfHoses} hoses`
                  : ""}
                . The part list follows the example fanless tray in NVIDIA's
                MGX 1.2 specification, which does not name Vera Rubin; which
                front bay holds which card is this twin's choice. Click a
                block to pin what it is; the full map lives under Inside
                the tray.
              </div>
            </div>
          </div>

          <aside className="controls">
            <AssembleControls
              scenarios={scenarios}
              scenarioId={scenario}
              onScenario={chooseScenario}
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
            <AssembleCounters
              arithmetic={arithmetic}
              rackMates={
                anatomy?.connections.filter(
                  (c) => c.scope === "edge" && c.join === "blindmate",
                ).length
              }
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              assemblyFault={comparison !== null}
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
