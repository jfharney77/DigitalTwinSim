import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchFrame,
  fetchHeartbeat,
  HEARTBEAT_DEFAULTS,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { BoardView } from "./components/BoardView";
import { FrameControls } from "./components/FrameControls";
import { WindowPanel } from "./components/WindowPanel";
import { MachinePanel } from "./components/MachinePanel";
import { FrameCounters } from "./components/FrameCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "./types";
import type { BoardAnatomy, FrameState, LedgerLine, MachineMotion } from "./types";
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

// The trace page's hash is a small key=value list:
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
// All of them fall through pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

const SCENARIO_IDS = [DEFAULT_SCENARIO, "safety-mcu-heartbeat-lost"];

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// The starting cursor a #step=/#phase= link names, or null when the hash
// names neither (or an unknown phase) and playback starts at 0.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase !== undefined) {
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
  const [scenarioInfo, setScenarioInfo] = useState<ScenarioInfo | null>(null);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in
    // the address bar.
    const want =
      page === "poweron" && scenario !== DEFAULT_SCENARIO
        ? `scenario=${scenario}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  const [anatomy, setAnatomy] = useState<BoardAnatomy | null>(null);
  const [trace, setTrace] = useState<FrameState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [ledgers, setLedgers] = useState<{ frame: LedgerLine[]; stop: LedgerLine[] }>({
    frame: [],
    stop: [],
  });
  const [motion, setMotion] = useState<MachineMotion | null>(null);
  // For the ledgers on the board (DCI-346): the default trace places the
  // frame stages a failure scenario does not replay, and the approach speed
  // is the heartbeat planner's own K, read once.
  const [defaultTrace, setDefaultTrace] = useState<FrameState[]>([]);
  const [travelMmPerMs, setTravelMmPerMs] = useState<number | null>(null);
  // The machine panel's pick and the stopping time the heartbeat panel counts.
  const [machine, setMachine] = useState<{ id: string; stoppingMs: number } | null>(null);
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
  // A new scenario is a new trace, which starts from the hash's step
  // or from zero.
  const appliedFor = useRef<string | null>(null);
  const loadedOnce = useRef(false);
  // The guided tour pins steps of the default trace, so the tour page
  // plays that one whatever the trace page has selected.
  const liveScenario = page === "tour" ? DEFAULT_SCENARIO : scenario;
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<FrameState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchFrame(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setScenarioInfo(po.scenario ?? null);
        traceRef.current = po.trace;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setMotion(po.motion ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setLedgers({ frame: po.frameLedger, stop: po.stopLedger });
        if (appliedFor.current !== liveScenario) {
          const s = initialStepFromHash(po.trace);
          if (loadedOnce.current) {
            stop();
            setCursor(s ?? 0);
          } else if (s !== null) {
            setCursor(s);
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
    fetchHeartbeat(HEARTBEAT_DEFAULTS)
      .then((h) => setTravelMmPerMs(h.kMmPerS / 1000))
      .catch(() => setTravelMmPerMs(null)); // no ruler; the tags still draw
  }, []);

  useEffect(() => {
    if (scenario === DEFAULT_SCENARIO || defaultTrace.length > 0) return;
    fetchFrame(DEFAULT_SCENARIO)
      .then((po) => setDefaultTrace(po.trace))
      .catch(() => setDefaultTrace([])); // unplaced frame stages draw no tag
  }, [scenario, defaultTrace.length]);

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
      // Linger on long stages (the heartbeat window) so their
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
      const next = pageFromHash();
      setPage(next);
      if (next !== "poweron") return;
      const nextScenario = scenarioFromHash();
      if (nextScenario !== scenarioRef.current) {
        // A different trace: the fetch effect places the cursor once it
        // has the right steps to place it in.
        appliedFor.current = null;
        setScenario(nextScenario);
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
        <h1>NVIDIA IGX</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Frame and stop
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the board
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
            {state ? `${state.label} · t+${state.elapsedMs} ms` : "—"}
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
              // BoardView draws 105 x 67: the map plus margins and labels.
              stageAspect={105 / 67}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the landing page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <BoardView
                  anatomy={anatomy}
                  active={stage.lit}
                  hung={new Set(state?.hungRegions ?? [])}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  motion={state?.torqueRemovedMs != null ? motion : null}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · t+
                      {state.elapsedMs} ms (illustrative) · glass to glass{" "}
                      {state.glassToGlassMs} ms · since the hang{" "}
                      {state.stopLatencyMs} ms · AI stack{" "}
                      {state.aiPathAlive ? "running" : "hung"} · safe stop{" "}
                      {state.safeStopAsserted ? "asserted" : "not asserted"} ·
                      safety actions depending on the AI stack{" "}
                      {state.safetyActionsDependingOnAiStack}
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
            <h2>{scenarioInfo ? scenarioInfo.name : (intro?.title ?? "")}</h2>
            <p>{scenarioInfo ? scenarioInfo.summary : (intro?.body ?? "")}</p>
            {scenarioInfo && (
              <p className="scenario-line">
                <strong>What fails.</strong> {scenarioInfo.whatFails}{" "}
                <strong>What still holds.</strong> {scenarioInfo.whatHolds}
              </p>
            )}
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
                <BoardView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  hung={new Set(state?.hungRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  motion={state?.torqueRemovedMs != null ? motion : null}
                  frameLedger={ledgers.frame}
                  stopLedger={ledgers.stop}
                  trace={trace}
                  cursor={cursor}
                  placeTrace={scenario === DEFAULT_SCENARIO ? undefined : defaultTrace}
                  travelMmPerMs={travelMmPerMs}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {scenarioInfo && (
                <div className="scenario-basis">
                  <p>
                    <strong>What is documented and what is this twin's reading.</strong>{" "}
                    {scenarioInfo.basis}
                  </p>
                  <div className="an-sources">
                    {scenarioInfo.sources.map((src) => (
                      <a key={src.url} href={src.url} target="_blank" rel="noreferrer">
                        {src.label} ↗
                      </a>
                    ))}
                  </div>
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
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step. The
                top band is the frame&apos;s path from camera to display; the
                lower band is the safety chain, which is lit on every step
                because it never stops watching. Blocks drawn with a dashed
                red outline have hung. The faint outline is the Thor
                system-on-chip: the Functional Safety Island is on the same
                chip as the CPU complex and the GPU, below the line that
                marks their domain. NVIDIA documents the parts; the stop
                chain and every millisecond are this twin&apos;s
                illustration. The tag on a wire is the milliseconds of the
                stage that ends there, dim until that stage has run. Once the
                stop clock starts, the bar under the machine is how much
                closer a hand could come in that time at the twin&apos;s
                illustrative approach speed, hatched for the part spent
                waiting for the timeout. Click a block to pin what it is; the
                full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <FrameControls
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
            <FrameCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              frameLedger={ledgers.frame}
              stopLedger={ledgers.stop}
            />
            {scenario === DEFAULT_SCENARIO && (
              <>
                <MachinePanel
                  selected={machine?.id ?? null}
                  onSelect={(id, stoppingMs) => setMachine({ id, stoppingMs })}
                />
                <WindowPanel stoppingMs={machine?.stoppingMs ?? null} />
              </>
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
