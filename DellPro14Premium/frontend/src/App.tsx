import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchModels, fetchRepair, fetchScenarios, fetchTour } from "./api";
import { ConfigPicker } from "./components/ConfigPicker";
import { DrivePicker } from "./components/DrivePicker";
import { FleetPage } from "./components/FleetPage";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PathView } from "./components/PathView";
import { RepairControls } from "./components/RepairControls";
import { RepairCounters } from "./components/RepairCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  LaptopAnatomy,
  ModelsResponse,
  RepairState,
  ScenarioInfo,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "repair" | "fleet" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#fleet")) return "fleet";
  return "repair";
}

const PAGE_HASH: Record<Page, string> = {
  repair: "",
  fleet: "fleet",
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

// #build=<id> runs the repair on one Pro 14 Plus configuration card.
function buildFromHash(): string | null {
  const m = window.location.hash.match(/^#build=([a-z0-9_]+)$/i);
  return m ? m[1] : null;
}

// #scenario=<id> plays the repair on an encrypted drive.
function scenarioFromHash(): string | null {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/^#step=(\d+)$/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/^#phase=([a-z0-9_-]+)$/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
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
      : !/^#(anatomy|components|usecases|tour|fleet)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<LaptopAnatomy | null>(null);
  const [trace, setTrace] = useState<RepairState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [shipDays, setShipDays] = useState(5);
  const [config, setConfig] = useState<string | null>(buildFromHash);
  const [models, setModels] = useState<ModelsResponse | null>(null);
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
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
  const traceRef = useRef<RepairState[]>([]);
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
  // The tour narrates the Pro 14 Premium's trace, whatever build is picked.
  const shownConfig = page === "tour" ? null : config;
  const shownScenario = page === "tour" ? null : scenario;
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchRepair(shownConfig, shownScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setShipDays(po.shipRoundTripDays);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, shownConfig, shownScenario]);

  useEffect(() => {
    fetchModels()
      .then(setModels)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  const pickBuild = useCallback((id: string | null) => {
    setConfig(id);
    setScenario(null); // the drive stories are told on the Premium only
    window.history.replaceState(
      null,
      "",
      id ? `#build=${id}` : window.location.pathname + window.location.search,
    );
  }, []);

  const pickScenario = useCallback((id: string | null) => {
    if (timer.current !== null) clearInterval(timer.current);
    timer.current = null;
    setRunning(false);
    setCursor(0); // the stories differ in length
    setScenario(id);
    setConfig(null);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
    );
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

  // A build with no vPro label ends the trace with its laptop shipped. So
  // does a drive nobody can unlock, but only its last stretch is different.
  const shippedAtEnd = (trace[trace.length - 1]?.devicesShipped ?? 0) > 0;
  const keyless = trace[trace.length - 1]?.recoveryKeySource === "none";
  const boxed = shippedAtEnd && !keyless;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the slow stretch (the repair itself) so its cost is
      // visible.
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
      // A #build= link picks a build; a bare hash goes back to the Premium.
      const h = window.location.hash;
      const build = buildFromHash();
      if (build !== null || h === "" || h === "#") setConfig(build);
      const drive = scenarioFromHash();
      if (drive !== null || build !== null || h === "" || h === "#") {
        setScenario(drive);
        if (drive !== null) {
          setConfig(null);
          setCursor(0);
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
        <h1>Dell Pro 14 Premium</h1>
        <nav className="nav">
          <button
            className={page === "repair" ? "active" : ""}
            onClick={() => setPage("repair")}
          >
            A remote repair
          </button>
          <button
            className={page === "fleet" ? "active" : ""}
            onClick={() => setPage("fleet")}
          >
            A whole fleet
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the laptop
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
        {page === "repair" && (
          <span className="sub">
            {state ? `${state.label} · devices shipped ${state.devicesShipped}` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "fleet" && <FleetPage />}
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
              // PathView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the repair page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PathView
                  anatomy={anatomy}
                  active={stage.lit}
                  pathId={state?.activePath ?? null}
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
                      Repair trace: <strong>{state.label}</strong> · channel{" "}
                      {state.channel} · OS hops on the path{" "}
                      {state.activePath ? state.osHopsOnPath : "—"} · devices
                      shipped {state.devicesShipped} · without out-of-band{" "}
                      {state.shippedWithoutOob}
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

      {page === "repair" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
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
              {anatomy && (
                <PathView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  pathId={state?.activePath ?? null}
                  selected={regionId}
                  onSelect={setRegionId}
                  driveLocked={state?.driveLocked}
                />
              )}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={cursor} />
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
                Highlighted blocks are the parts doing work at this step, and
                the line is the route a technician's commands take. A solid
                line ends inside Windows: that is in-band management, and it
                disappears when Windows fails. A dashed line ends at the
                management engine in the bottom band, then at the power
                control or the screen: that is out-of-band, and it does not
                pass through Windows or the SSD. The 5G modem never lights,
                because the management engine cannot use it. Click a block to
                pin what it is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <RepairControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              boxed={boxed}
              keyless={keyless}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <RepairCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              shipRoundTripDays={shipDays}
              boxed={boxed}
              keyless={keyless}
            />
            <DrivePicker
              scenarios={scenarios}
              scenario={scenario}
              onSelect={pickScenario}
            />
            {models && (
              <ConfigPicker data={models} config={config} onSelect={pickBuild} />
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
