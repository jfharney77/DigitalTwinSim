import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchDesk, fetchScenarios, fetchTour } from "./api";
import { NetworkPanel } from "./components/NetworkPanel";
import { RoomPanel } from "./components/RoomPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DeskView } from "./components/DeskView";
import type { NetworkDrawing } from "./components/DeskView";
import { DeskControls } from "./components/DeskControls";
import { DeskCounters } from "./components/DeskCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { DeskState, DeskAnatomy, NetworkRow, ScenarioInfo } from "./types";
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

// #scenario=<id> · #scenario=<id>&step=N — the only scenario is the one
// GET /api/scenarios lists, so anything else plays the default trace.
function scenarioFromHash(): string | null {
  return /(?:^#|&)scenario=wired-only(?:&|$)/.test(window.location.hash)
    ? "wired-only"
    : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/(?:^#|&)step=(\d+)(?:&|$)/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/(?:^#|&)phase=([a-z0-9_-]+)(?:&|$)/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace plays on the call page; null is the default.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [rows, setRows] = useState<NetworkRow[]>([]);
  const [fix, setFix] = useState("");
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the call page keeps the chosen scenario in the URL.
    const want =
      page === "day" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<DeskAnatomy | null>(null);
  const [trace, setTrace] = useState<DeskState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [maxWall, setMaxWall] = useState(0);
  const [operating, setOperating] = useState(0);
  const [devices, setDevices] = useState<string[]>([]);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace.
  const hashApplied = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<DeskState[]>([]);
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
  // The tour's cursor indexes the default trace, so it never sees a scenario.
  const liveScenario = page === "tour" ? null : scenario;
  useEffect(() => {
    let current = true;
    Promise.all([fetchAnatomy(), fetchDesk(liveScenario)])
      .then(([an, po]) => {
        if (!current) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setMaxWall(po.maxWallWatts);
        setOperating(po.operatingWatts);
        setDevices(po.devices);
        const key = liveScenario ?? "";
        if (hashApplied.current !== key) {
          const first = hashApplied.current === null;
          hashApplied.current = key;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      current = false;
    };
  }, [level, liveScenario]);

  // The scenario list and the two-row comparison, which the default page
  // shows too.
  useEffect(() => {
    fetchScenarios()
      .then((list) => {
        setScenarios(list);
        return list.length > 0 ? fetchDesk(list[0].id) : null;
      })
      .then((r) => {
        setRows(r?.comparison ?? []);
        setFix(r?.fix ?? "");
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  const pickScenario = (id: string | null) => {
    stop();
    setScenario(id);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
    );
  };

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
      // Linger on the stage a person actually waits for (the switch, while
      // one computer loses the devices and the other finds them).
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
        const next = scenarioFromHash();
        if (next !== scenarioRef.current) {
          // A new scenario is a new trace; the fetch places the cursor.
          stop();
          setScenario(next);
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

  // What to print inside the camera and the panel, and which computer is
  // tagged as having the hub. All of it is read from the trace step.
  const regionText: Record<string, string> = {};
  const tags: Record<string, string> = {};
  if (state) {
    regionText.camera = state.shutterClosed
      ? "Camera · shutter closed"
      : state.cameraImage
        ? "Camera · image"
        : "Camera · idle";
    const video = state.hosts.find((h) => h.hasVideo);
    if (video) regionText.panel = `Panel · ${video.label}`;
    for (const h of state.hosts) {
      const parts = [h.inCall ? "IN CALL" : "", h.hasUsb ? "HAS THE HUB" : ""];
      const tag = parts.filter(Boolean).join(" · ");
      if (tag) tags[h.id] = tag;
    }
  }

  // Scenario only: which computer the wired network reaches, and what each
  // computer's network is.
  let network: NetworkDrawing | undefined;
  if (state?.networkPath) {
    const holder = state.devicesOn.ethernet;
    const laptop = state.networkPath === "monitor-ethernet";
    network = {
      owner: laptop ? "laptop" : holder === "desktop" ? "desktop" : null,
      captions: {
        laptop: laptop ? "Network: monitor's port" : "Network: none",
        ...(holder === "desktop" ? { desktop: "Network: monitor's port" } : {}),
      },
    };
  }

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro P 27 Conferencing Monitor</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One call
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the monitor
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Ports &amp; features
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
              ? `${state.label} · call using ${state.callDevices} of 3 devices`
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
              // DeskView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the desk page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <DeskView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  owners={state?.regionOwners}
                  regionText={regionText}
                  tags={tags}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Call trace: <strong>{state.label}</strong> · hub belongs to{" "}
                      {state.usbHost} · camera image {state.cameraImage ? "yes" : "no"} ·
                      call using {state.callDevices} of 3 devices · devices split{" "}
                      {state.devicesSplit} · wall {state.wallWatts} W (draws
                      illustrative)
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
                <DeskView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  owners={state?.regionOwners}
                  regionText={regionText}
                  tags={tags}
                  network={network}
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
              <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step, and
                a connector is drawn solid once both of its ends are. Each
                computer has a colour. The panel takes the colour of the
                computer whose picture it shows, and the hub and every
                device behind it take the colour of the computer that can
                see them. Watch them change colour together at the switch.
                Click a block to pin what it is.
              </div>
            </div>
            <RoomPanel />
          </div>

          <aside className="controls">
            <DeskControls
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
            <DeskCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              devices={devices}
              maxWallWatts={maxWall}
              operatingWatts={operating}
              viz={viz}
              trace={trace}
            />
            <NetworkPanel
              scenarios={scenarios}
              current={scenario}
              rows={rows}
              fix={fix}
              onPick={pickScenario}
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
