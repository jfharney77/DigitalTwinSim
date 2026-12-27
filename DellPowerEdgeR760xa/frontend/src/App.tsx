import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchBuilds, fetchExchange, fetchPowerOn, fetchTour } from "./api";
import { ExchangePanel } from "./components/ExchangePanel";
import { AnatomyPage } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { LimitsPage } from "./components/LimitsPage";
import { buildFromHash, DEFAULT_BUILD, hashParams } from "./hash";
import { ChassisView } from "./components/ChassisView";
import { IsoMap } from "./components/IsoMap";
import { IsoSwitch, hasDepth, useIsoMode } from "@twinsim/twin-ui";
import { PowerOnControls } from "./components/PowerOnControls";
import { PowerOnCounters } from "./components/PowerOnCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { AskPanel } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BuildInfo,
  ChassisAnatomy,
  ExchangeResponse,
  PowerOnResponse,
  PowerOnState,
  RegionKind,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

// The trace step the exchange timing belongs to (engine.py).
const EXCHANGE_STEP = "Cards exchange results";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "limits" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#limits")) return "limits";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
  anatomy: "anatomy",
  limits: "limits",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// Deep-link into the trace: /#step=N or /#phase=<name>, optionally with
// &build=<id>. Returns the starting cursor, or null when the hash names none.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const params = hashParams();
  const step = params.get("step");
  if (step !== null && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = params.get("phase");
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

// Keep in sync with KIND_STYLE in ChassisView.tsx.

const KIND_LABEL: Record<RegionKind, string> = {
  gpu: "GPU card positions",
  storage: "storage (drives, boot module)",
  cooling: "fans",
  cpu: "processors",
  memory: "memory (DIMM banks)",
  power: "power delivery",
  expansion: "rear risers and network",
  management: "management (iDRAC, panels)",
  board: "system board",
};

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (e.g. #anatomy/<regionId>, #step=N). Comparing
    // pages rather than prefixes matters for the power-on page, whose hash is
    // empty: every hash starts with "#", so a prefix check never cleared a
    // leftover #anatomy and a reload landed back on the wrong page.
    if (pageFromHash() !== page) {
      window.location.hash = PAGE_HASH[page];
    }
    document.body.classList.add("dell-body");
  }, [page]);

  const [build, setBuild] = useState(buildFromHash);
  const [builds, setBuilds] = useState<BuildInfo[]>([]);
  const [anatomy, setAnatomy] = useState<ChassisAnatomy | null>(null);
  const [response, setResponse] = useState<PowerOnResponse | null>(null);
  const [trace, setTrace] = useState<PowerOnState[]>([]);
  const [intro, setIntro] = useState("");
  const [viz, setViz] = useState<Viz | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exchange, setExchange] = useState<ExchangeResponse | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  // Bumped when a #tour/<id> link arrives in an open tab: the player reads
  // its starting step once, at mount, so a new key remounts it there.
  const [tourKey, setTourKey] = useState(0);
  const level = useLevel();
  const iso = useIsoMode(anatomy ? hasDepth(anatomy.regions) : false);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply a #step=/#phase= deep link only on the first successful trace load,
  // so a reading-level refetch does not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<PowerOnState[]>([]);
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
  // The tour is narrated over the default build.
  const shownBuild = page === "tour" ? DEFAULT_BUILD : build;

  useEffect(() => {
    fetchBuilds()
      .then(setBuilds)
      .catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    let live = true;
    Promise.all([fetchAnatomy(shownBuild), fetchPowerOn(shownBuild)])
      .then(([an, po]) => {
        if (!live) return;
        setAnatomy(an);
        setResponse(po);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro(po.intro ?? "");
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(po.trace);
          if (start !== null) setCursor(start);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      live = false;
    };
  }, [level, shownBuild]);

  useEffect(() => {
    let live = true;
    fetchExchange(build)
      .then((x) => {
        if (live) setExchange(x);
      })
      .catch((e) => setError(String(e)));
    return () => {
      live = false;
    };
  }, [level, build]);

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
    // restart if finished
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (memory training, drive spin-up) so their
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

  // Follow the hash after load: in-page links (the use-case page's "Go
  // deeper" buttons), the back button, and a #step=/#phase= link typed into
  // an open tab all change the hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      // Only a hash that names a build changes it; #anatomy keeps the pick.
      if (hashParams().has("build")) setBuild(buildFromHash());
      const tourStep = tourStepFromHash();
      if (tourStep !== null && tourStep !== tourStart.current) {
        tourStart.current = tourStep;
        setTourKey((k) => k + 1);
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

  const pickBuild = (id: string) => {
    stop();
    setBuild(id);
    window.history.replaceState(null, "", id === DEFAULT_BUILD ? window.location.pathname : `#build=${id}`);
  };

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>PowerEdge&nbsp;R760xa</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Power-on
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the chassis
          </button>
          <button
            className={page === "limits" ? "active" : ""}
            onClick={() => setPage("limits")}
          >
            Thermal limits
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
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage build={build} />}
      {page === "limits" && <LimitsPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}

      {page === "tour" && (
        <div className="tour-page">
          {(tourError || error) && (
            <div className="mini an-error">{tourError ?? error}</div>
          )}
          {tour && anatomy && (
            <TourPlayer
              key={tourKey}
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              stageAspect={2}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the power-on page plays.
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
                <ChassisView
                    anatomy={anatomy}
                    active={stage.lit}
                    selected={regionId}
                    onSelect={(id) => {
                      setRegionId(id);
                      if (id) stage.onRegionClick(id);
                    }}
                    camera={stage.viewBox}
                    regionLook={stage.regionLook}
                    riseC={state?.processorInletAboveRoomC}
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
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s; {state.processorInletAboveRoomC.toFixed(1)} K
                      added to processor inlet (illustrative)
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
            <h2>The cards breathe first</h2>
            {/* Leveled prose, served with the trace (engine.INTRO). */}
            <p>{intro}</p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="uc-tabs build-row">
              {builds.map((b) => (
                <button
                  key={b.id}
                  className={b.id === build ? "active" : ""}
                  onClick={() => pickBuild(b.id)}
                >
                  {b.label}
                </button>
              ))}
            </div>
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ChassisView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  riseC={state?.processorInletAboveRoomC}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.label === EXCHANGE_STEP && exchange?.buildId === build && (
                <ExchangePanel data={exchange} />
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
              {response && (
                <div className="mini an-hint">
                  {response.build.supply}. {response.build.card}:{" "}
                  {response.build.cardWatts} W ({response.build.cardWattsBasis}).
                  At full load, on other airflow guesses:{" "}
                  {response.flowSensitivity
                    .map((p) => `${p.cfm} CFM gives ${p.riseC} K`)
                    .join(", ")}
                  .
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step.
                Click a block to pin what it is; the full tour lives under
                Inside the chassis.
              </div>
            </div>
          </div>

          <aside className="controls">
            <PowerOnControls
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
            <PowerOnCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {/* Renders nothing unless the backend has an API key (spec 31). */}
            {state && (
              <AskPanel
                step={state.step}
                stepLabel={state.label}
                level={level}
                onGoToStep={(id) => {
                  const i = trace.findIndex((s) => s.step === id);
                  if (i >= 0) {
                    stop();
                    setCursor(i);
                  }
                }}
              />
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
