import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchPowerOn, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { NodeView } from "./components/NodeView";
import { PowerOnControls } from "./components/PowerOnControls";
import { PowerOnCounters } from "./components/PowerOnCounters";
import { NicFaultPanel } from "./components/NicFaultPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { NodeAnatomy, PowerOnResponse, PowerOnState, ScenarioInfo } from "./types";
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

// #scenario=<id> plays a failure instead of the default trace.
function scenarioFromHash(): string | null {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step, also
// after a scenario (#scenario=<id>&step=N); all fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash.replace(/^#scenario=[a-z0-9-]+&?/i, "#");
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
  // Which trace plays on the power-on page; null is the default.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [extra, setExtra] = useState<Pick<PowerOnResponse, "repairs" | "sources">>({});
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps the chosen scenario in the URL.
    const want =
      page === "poweron" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<NodeAnatomy | null>(null);
  const [trace, setTrace] = useState<PowerOnState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [viz, setViz] = useState<Viz | null>(null);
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
  // Apply the #step=/#phase= deep-link once per trace: a reading-level
  // refetch must not yank the cursor back.
  const hashApplied = useRef<string | null>(null);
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
  // The tour's cursor indexes the default trace, so it never sees a scenario.
  const liveScenario = page === "tour" ? null : scenario;
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchPowerOn(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setExtra({ repairs: po.repairs, sources: po.sources });
        setIntro({ title: po.introTitle, body: po.intro });
        const key = liveScenario ?? "";
        // The tour holds its own cursor; leave it alone there.
        if (hashApplied.current !== key && page !== "tour") {
          hashApplied.current = key;
          setCursor(initialStepFromHash(po.trace) ?? 0);
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario]);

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
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (GPU init and HBM training) so their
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
      const next = scenarioFromHash();
      if (pageFromHash() === "poweron" && next !== scenarioRef.current) {
        // A different trace: the fetch effect applies the step once it lands.
        stop();
        setScenario(next);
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

  const pickScenario = (id: string | null) => {
    stop();
    setScenario(id);
    setCursor(0);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
    );
  };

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
        <h1>PowerEdge XE9780</h1>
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
            Inside the server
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
            {state
              ? `${state.label} · ${
                  scenario ? "order only, no durations" : `t+${state.elapsedSeconds}s`
                }`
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
              // NodeView draws 105 x 79: the map plus margins and labels.
              stageAspect={105 / 79}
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
              renderStage={(stage) => (
                <NodeView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  nvlinkLive={(state?.gpusInDomain ?? 0) > 0}
                  fabricLive={(state?.gpuFabricPortsUp ?? 0) > 0}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Power-on trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · fabric ports up{" "}
                      {state.gpuFabricPortsUp} / 8 · PCIe slots used for GPU
                      networking {state.pcieSlotsUsedForGpuNetworking} · fans{" "}
                      {state.fanWatts} W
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
              <div className="btnrow scenario-picker">
                <button
                  className={scenario === null ? "active" : ""}
                  aria-pressed={scenario === null}
                  onClick={() => pickScenario(null)}
                >
                  Power-on
                </button>
                {scenarios.map((s) => (
                  <button
                    key={s.id}
                    className={scenario === s.id ? "active" : ""}
                    aria-pressed={scenario === s.id}
                    title={s.summary}
                    onClick={() => pickScenario(s.id)}
                  >
                    {s.title}
                  </button>
                ))}
              </div>
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <NodeView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  nvlinkLive={(state?.gpusInDomain ?? 0) > 0}
                  fabricLive={(state?.gpuFabricPortsUp ?? 0) > 0}
                  // The trace page only: lanes, air and the supply-bank bar.
                  state={state}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {scenario && extra.repairs && (
                <div className="repair-rows">
                  <h3>What the repair takes</h3>
                  {extra.repairs.map((r) => (
                    <div className="repair-row" key={r.id}>
                      <strong>{r.part}</strong>
                      <span>{r.where}</span>
                      <span>{r.work}</span>
                    </div>
                  ))}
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
              {scenario && (
                <div className="mini an-hint">
                  The grey blocks and lines are GPU 5&apos;s own road, which is
                  down. A dashed line is traffic crossing NVLink to leave
                  through another GPU&apos;s port. The time factor is a
                  bandwidth bound: it ignores latency and the NVLink hop, which
                  is far faster than a port. The steps show the order of
                  events, not how long they take.
                  {extra.sources?.map((s) => (
                    <span key={s.url}>
                      {" "}
                      <a href={s.url} target="_blank" rel="noreferrer">
                        {s.label}
                      </a>
                      .
                    </span>
                  ))}
                </div>
              )}
              {!scenario && <div className="mini an-hint">
                Highlighted blocks are the parts doing work at this step. The map
                is logical, in three bands: the host on top, the HGX B300 GPU
                tray in the middle, the power supplies below. Lines show the
                tray&apos;s wiring: each GPU to the NVLink switches, and each
                GPU to its own SuperNIC and on to its own OSFP port. All of
                them stay inside the tray band, and none runs up to the four
                PCIe slots, which is why the slot counter reads zero. A wide
                band under a line is that GPU&apos;s lane: dashed as far as
                power has reached, solid once all eight ports are up, when
                the four slots are hatched. The GPU fans light one step before
                the GPUs do, and the arrows across the tray are their air:
                one arrow per fan bank for each 15% of fan speed. The bar in
                the supply blocks is the server&apos;s draw against one bank of
                six supplies, 19,200 W, with the fans&apos; share pale; the
                watts are illustrative and the supply count is Dell&apos;s. The
                trace shows
                NVLink before the ports to separate inside from outside;
                neither waits on the other in a real server. Click a block to
                pin what it is; the full tour lives under Guided tour.
              </div>}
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
              note={
                scenario
                  ? "This failure is a fixed trace computed by the backend; Run only plays it back, and Step walks one event at a time."
                  : undefined
              }
            />
            <PowerOnCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {scenario === "port-down" && <NicFaultPanel />}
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
