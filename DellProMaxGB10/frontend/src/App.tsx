import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchPair, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PairView } from "./components/PairView";
import type { CableTraffic, Outage } from "./components/PairView";
import { PairControls } from "./components/PairControls";
import { PairCounters } from "./components/PairCounters";
import { SplitChoice } from "./components/SplitChoice";
import { MemoryBars } from "./components/MemoryBars";
import { TurnStrip } from "./components/TurnStrip";
import { barsShown, stripRow } from "./turnStrip";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz, TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { PairState, PairAnatomy, ScenarioInfo, TokenSegments } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "pair" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "pair";
}

const PAGE_HASH: Record<Page, string> = {
  pair: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Only the peer-lost steps carry the fields the outage drawing needs.
function outageOf(state: PairState | null): Outage | undefined {
  if (!state || state.partialModelGb === undefined) return undefined;
  return {
    unitDown: state.unitsPowered < 2,
    cableDown: !state.linkUp,
    halfGb: state.partialModelGb,
    modelGb: state.requestedModelGb,
    poolGb: 128,
  };
}

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #scenario=peer-lost plays the loss of the second unit; no scenario is the
// pairing trace.
const PEER_LOST = "peer-lost";
function scenarioFromHash(): string {
  const want = new URLSearchParams(window.location.hash.slice(1)).get("scenario");
  return want === PEER_LOST ? want : "";
}

// #step=N / #phase=<name> deep-links start playback at a chosen step, alone or
// after #scenario=<id>&; all fall through pageFromHash() to the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const params = new URLSearchParams(window.location.hash.slice(1));
  const step = params.get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = params.get("phase");
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

// What is crossing the cable at a step: half the model (once, at the split),
// each token's activations, or nothing.
function trafficOf(state: PairState | null): CableTraffic {
  if (!state) return "none";
  if (state.phase === "split" || state.phase === "reload") return "weights";
  return state.cableKbPerToken > 0 ? "tokens" : "none";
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

  const [anatomy, setAnatomy] = useState<PairAnatomy | null>(null);
  const [trace, setTrace] = useState<PairState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [scenario, setScenario] = useState(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [assumptions, setAssumptions] = useState<string[]>([]);
  const [turns, setTurns] = useState<TokenSegments | null>(null);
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
  const traceRef = useRef<PairState[]>([]);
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
    // A slow answer for a scenario the reader has left must not land.
    let stale = false;
    Promise.all([fetchAnatomy(), fetchPair(scenario)])
      .then(([an, po]) => {
        if (stale) return;
        setAssumptions(po.assumptions ?? []);
        setTurns(po.tokenSegments ?? null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, scenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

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
  const litRow = state ? stripRow(state.phase) : null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (splitting the model across the cable) so their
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
      const wanted = scenarioFromHash();
      if (wanted !== scenarioRef.current) {
        // A new trace starts from its first step, or from the one the hash
        // names once it has arrived.
        scenarioRef.current = wanted;
        setScenario(wanted);
        hashApplied.current = false;
        stop();
        if (pageFromHash() === "pair") setCursor(0);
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
        <h1>Dell Pro Max with GB10</h1>
        <nav className="nav">
          <button
            className={page === "pair" ? "active" : ""}
            onClick={() => setPage("pair")}
          >
            Two boxes, one cable
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the pair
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
        {page === "pair" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : "—"}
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
              // PairView draws 105 x 69: the map plus margins and labels.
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
                <PairView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  traffic={trafficOf(state)}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · switches{" "}
                      {state.switchesBetweenUnits} · pool {state.memoryPoolGb} GB ·{" "}
                      {state.tokensPerSecond} tokens/s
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

      {page === "pair" && (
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
                <PairView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  traffic={trafficOf(state)}
                  outage={outageOf(state)}
                />
              )}
              {turns && litRow && <TurnStrip turns={turns} lit={litRow} />}
              {turns && state && barsShown(state.phase) && (
                <MemoryBars state={state} turns={turns} />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceHeroCounters
                specs={viz?.heroCounters}
                trace={trace}
                cursor={cursor}
              />
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              <div className="mini an-hint">
                {scenario ? (
                  "A dashed, empty block has dropped out. The hatched patch is the half of the model the first unit holds and cannot use. Watch tokens not produced, and units able to serve."
                ) : (
                  <>
                    Highlighted blocks are the parts doing work at this step.
                    Watch switches between the units: it reads zero on every
                    step, because one cable is the whole network. Memory a model
                    can use doubles when the link comes up; address spaces does
                    not go back to one. The solid line is half the model
                    crossing the cable, once; the dashed line is each token's
                    activations crossing it, a few kilobytes at a time. Click a
                    block to pin what it is; the full tour lives under Guided
                    tour.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <section className="an-panel scenario-panel">
              <h2>Scenario</h2>
              <select
                aria-label="Scenario"
                value={scenario}
                onChange={(e) => {
                  window.location.hash = e.target.value
                    ? `scenario=${e.target.value}`
                    : "";
                }}
              >
                <option value="">Pairing two boxes</option>
                {scenarios.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.title}
                  </option>
                ))}
              </select>
              <p className="mini">
                {scenarios.find((s) => s.id === scenario)?.summary}
              </p>
            </section>
            <PairControls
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
            <PairCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {scenario ? (
              <section className="an-panel assumptions">
                <h2>What this assumes</h2>
                {assumptions.map((a) => (
                  <p className="mini" key={a}>
                    {a}
                  </p>
                ))}
              </section>
            ) : (
              <SplitChoice />
            )}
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
