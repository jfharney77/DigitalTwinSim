import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  PROBE_DEFAULTS,
  PROBE_SCENARIO,
  fetchAnatomy,
  fetchStartup,
  fetchScenarios,
  fetchTour,
} from "./api";
import type { ProbeSettings } from "./api";
import { ProbePanel } from "./components/ProbePanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { StackView } from "./components/StackView";
import { StartupControls } from "./components/StartupControls";
import { StartupCounters } from "./components/StartupCounters";
import { ContextFitPanel } from "./components/ContextFitPanel";
import { FleetPanel } from "./components/FleetPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "./types";
import type {
  ContextFit,
  Ledger,
  ProbeReadout,
  StackAnatomy,
  StartupState,
  RegionKind,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "startup" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "startup";
}

const PAGE_HASH: Record<Page, string> = {
  startup: "",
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

const SCENARIO_IDS = [DEFAULT_SCENARIO, "no-profile-fits", PROBE_SCENARIO];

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
      page === "startup" && scenario !== DEFAULT_SCENARIO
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

  const [anatomy, setAnatomy] = useState<StackAnatomy | null>(null);
  const [trace, setTrace] = useState<StartupState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [ledger, setLedger] = useState<Ledger | null>(null);
  const [contextFit, setContextFit] = useState<ContextFit | null>(null);
  const [probe, setProbe] = useState<ProbeReadout | null>(null);
  const [probeSettings, setProbeSettings] = useState<ProbeSettings>(PROBE_DEFAULTS);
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
  const traceRef = useRef<StartupState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchStartup(liveScenario, probeSettings)])
      .then(([an, po]) => {
        if (stale) return;
        setScenarioInfo(po.scenario ?? null);
        traceRef.current = po.trace;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setLedger(po.ledger ?? null);
        setContextFit(po.contextFit ?? null);
        setProbe(po.probe ?? null);
        // Another budget can give a shorter trace.
        setCursor((c) => Math.min(c, po.trace.length - 1));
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
  }, [level, liveScenario, probeSettings, stop]);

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

  // A new probe setting is a new trace: playback stops.
  const changeProbe = useCallback(
    (next: Partial<ProbeSettings>) => {
      stop();
      setProbeSettings((s) => ({ ...s, ...next }));
    },
    [stop],
  );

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
      // Linger on the expensive step (the first download) so its cost is visible.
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
      if (next !== "startup") return;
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

  // What the trace says is inside a block at this step, drawn as a second
  // line in the block.
  const notes: Partial<Record<RegionKind, string>> = state
    ? {
        gpu:
          state.gpuCount > 0
            ? `${state.gpuCount} × ${state.gpuMemoryGbEach} GB · ${state.weightsInGpuMemoryGb} GB loaded`
            : "not yet detected",
        selector: state.selectedProfile || "nothing selected",
        cache: `${state.cacheGb} GB on ${state.host}`,
        manifest: `${state.profilesInManifest} profiles, no weights`,
        backend: state.backendUp ? "running" : "not started",
      }
    : {};

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA NIM</h1>
        <nav className="nav">
          <button
            className={page === "startup" ? "active" : ""}
            onClick={() => setPage("startup")}
          >
            One container start
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Container, host, registry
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
        {page === "startup" && (
          <span className="sub">
            {state
              ? `${state.label} · ${state.applicationCodeChanges} application code changes · ${state.bytesDownloadedOnRestart} bytes downloaded on restart`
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
              // StackView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the startup page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <StackView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  notes={notes}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Startup trace: <strong>{state.label}</strong> ·
                      application code changes{" "}
                      {state.applicationCodeChanges} · bytes downloaded on
                      restart {state.bytesDownloadedOnRestart} · selected
                      profile {state.selectedProfile || "not yet"} · in
                      cache {state.cacheGb} GB (illustrative)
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

      {page === "startup" && (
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
              className="primary session-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <StackView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  notes={notes}
                />
              )}
              {state && (
                <div className="session-desc">
                  <strong>{state.label}.</strong> {state.description}
                  {state.contextNote ? ` ${state.contextNote}` : ""}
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
                {scenario === PROBE_SCENARIO
                  ? "Highlighted blocks are the parts doing work when the step ends. Watch bytes downloaded on restart: every attempt after the first adds what it had to fetch. The host's cache stays dark when the cache is inside the container. Click a block to pin what it is."
                  : null}
                {scenario === PROBE_SCENARIO ? null : (
                  <>
                Highlighted blocks are the parts doing work at this step.
                Watch application code changes and bytes downloaded on
                restart: both read zero from docker run to the last request,
                while the selected profile changes when the GPUs do. An
                arrow into the selector means it is reading the manifest or
                the GPUs. An arrow from the registry is a download, and it
                appears on the first start of each host and never on the
                restart. The download step is the cost of the design. Click
                a block to pin what it is.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <StartupControls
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
            {probe && scenario === PROBE_SCENARIO && (
              <ProbePanel
                probe={probe}
                threshold={probeSettings.failureThreshold}
                cache={probeSettings.cache}
                onThreshold={(failureThreshold) => changeProbe({ failureThreshold })}
                onCache={(cache) => changeProbe({ cache })}
              />
            )}
            <StartupCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              ledger={ledger}
              contextFit={contextFit}
            />
            {scenario === DEFAULT_SCENARIO &&
              state?.phase === "download" &&
              state.host === trace.find((s) => s.phase === "download")?.host && (
                <FleetPanel />
              )}
            {contextFit && (
              <ContextFitPanel
                fit={contextFit}
                host={state && state.gpuCount > 0 ? state.host : null}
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
