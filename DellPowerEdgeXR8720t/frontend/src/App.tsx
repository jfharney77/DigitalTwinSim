import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  BASELINE,
  fetchAnatomy,
  fetchCages,
  fetchCellSite,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { FronthaulPanel } from "./components/FronthaulPanel";
import { ReachPage } from "./components/ReachPage";
import { UseCasePage } from "./components/UseCasePage";
import { SledView } from "./components/SledView";
import { CellSiteControls } from "./components/CellSiteControls";
import { CellSiteCounters } from "./components/CellSiteCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { SECTOR_TINTS, SPARE_TINT, TRANSPORT_TINT } from "./cageGlyphs";
import type {
  CagesResponse,
  CellSiteState,
  ScenarioInfo,
  SiteArithmetic,
  SledAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page =
  | "cellsite"
  | "reach"
  | "anatomy"
  | "components"
  | "usecases"
  | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#reach")) return "reach";
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "cellsite";
}

const PAGE_HASH: Record<Page, string> = {
  cellsite: "",
  reach: "reach",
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

// The bring-up page's hash is a list of key=value pairs:
// #step=N, #phase=<name>, #scenario=<id>, and combinations such as
// #scenario=timing-loss-tcxo&phase=muted.
function hashParams(): URLSearchParams {
  const h = window.location.hash.replace(/^#/, "");
  return /^(step|phase|scenario)=/.test(h)
    ? new URLSearchParams(h)
    : new URLSearchParams();
}

function scenarioFromHash(): string {
  return hashParams().get("scenario") ?? BASELINE;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  const step = p.get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = p.get("phase");
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#reach, /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(reach|anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<SledAnatomy | null>(null);
  const [trace, setTrace] = useState<CellSiteState[]>([]);
  const [arithmetic, setArithmetic] = useState<SiteArithmetic | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  // DCI-311: each cage's job. Numbers only, so fetched once at any level;
  // without it the map draws as it did before.
  const [cages, setCages] = useState<CagesResponse | null>(null);
  useEffect(() => {
    fetchCages().then(setCages).catch(() => setCages(null));
  }, []);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  // The tour narrates the bring-up, so it always plays the baseline trace.
  const activeScenario = page === "tour" ? BASELINE : scenario;
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<CellSiteState[]>([]);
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
    Promise.all([
      fetchAnatomy(),
      fetchCellSite(activeScenario),
      fetchScenarios(),
    ])
      .then(([an, po, sc]) => {
        setAnatomy(an);
        setScenarios(sc);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setArithmetic(po.arithmetic);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, activeScenario]);

  const chooseScenario = useCallback(
    (id: string) => {
      if (timer.current !== null) {
        clearInterval(timer.current);
        timer.current = null;
      }
      setRunning(false);
      setScenario(id);
      // A new outage starts where the bring-up ends, on the last bring-up
      // step, so the reader sees the outage begin; the baseline restarts.
      hashApplied.current = true;
      setCursor(id === BASELINE ? 0 : 8);
      window.history.replaceState(
        null,
        "",
        id === BASELINE ? "#" : `#scenario=${id}`,
      );
    },
    [],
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
      // Linger on long stages (the timing lock) so their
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
      if (pageFromHash() === "cellsite") setScenario(scenarioFromHash());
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
        <h1>PowerEdge XR8720t</h1>
        <nav className="nav">
          <button
            className={page === "cellsite" ? "active" : ""}
            onClick={() => setPage("cellsite")}
          >
            Cell-site bring-up
          </button>
          <button
            className={page === "reach" ? "active" : ""}
            onClick={() => setPage("reach")}
          >
            Distance to radios
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the sled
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
        {page === "cellsite" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "reach" && <ReachPage />}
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
              // SledView draws 105 x 55: the map plus margins and labels.
              stageAspect={105 / 55}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the bring-up page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <SledView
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
                      Bring-up trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · servers per
                      site {state.serversPerSite} · accelerator cards{" "}
                      {state.acceleratorCards} · clock{" "}
                      {state.timingLocked ? "locked" : "not locked"} · sectors
                      on air {state.sectorsOnAir} (illustrative) · unsynced
                      sectors {state.unsyncedSectors}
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

      {page === "cellsite" && (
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
                <SledView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  cells={
                    cages && state
                      ? {
                          cageJobs: cages.cageJobs,
                          sectors: cages.sectors,
                          transportLinksUp:
                            cages.transportLinksUp[scenario]?.[cursor] ?? 0,
                          state,
                        }
                      : undefined
                  }
                />
              )}
              {cages && (
                <ul className="cage-legend" aria-label="What the port cages are for">
                  {Array.from({ length: cages.sectors }, (_, i) => (
                    <li key={i}>
                      <span className="cage-swatch" style={{ background: SECTOR_TINTS[i % SECTOR_TINTS.length] }} />
                      Sector {i + 1} fronthaul
                    </li>
                  ))}
                  <li>
                    <span className="cage-swatch" style={{ background: TRANSPORT_TINT }} />
                    Transport and timing
                  </li>
                  <li>
                    <span className="cage-swatch cage-swatch-spare" style={{ borderColor: SPARE_TINT }} />
                    Spare
                  </li>
                </ul>
              )}
              {state && (
                <div className="poweron-desc">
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
                Each small cell is one SFP28 cage, filled when its link is
                up; four of the 24 stay empty on every step. Which cage does
                which job is this twin&apos;s drawing choice, not a Dell port
                map. The ring beside the timing block closes in two halves,
                SyncE and then PTP, before any sector goes on air.
                Highlighted blocks are the parts at work in this step. The
                faint outline is the one processor package: the cores and,
                inside it, the vRAN Boost accelerator that older builds
                carried on a card. Every port and the timing connectors are
                on the front face of the same sled. Watch the order: the
                clock locks before any radio link is used, and before any
                sector transmits. The sector count and the site&apos;s
                demand are illustrative; Dell publishes neither. The order
                shown is this twin&apos;s reading of common practice; watts
                and timings are illustrative. Click a block to pin what it
                is; the full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            {scenarios.length > 1 && (
              <section className="an-panel scenario-picker">
                <h2>Scenario</h2>
                <div className="btnrow">
                  {scenarios.map((sc) => (
                    <button
                      key={sc.id}
                      className={sc.id === scenario ? "active primary" : ""}
                      aria-pressed={sc.id === scenario}
                      onClick={() => chooseScenario(sc.id)}
                    >
                      {sc.name}
                    </button>
                  ))}
                </div>
                <p className="mini">
                  {scenarios.find((sc) => sc.id === scenario)?.summary ?? ""}
                </p>
              </section>
            )}
            <CellSiteControls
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
            <CellSiteCounters
              state={state}
              arithmetic={arithmetic}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {arithmetic && <FronthaulPanel arithmetic={arithmetic} />}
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
