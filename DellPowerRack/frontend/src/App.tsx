import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { madeOnSiteIds } from "./threadLayout";
import { fetchAnatomy, fetchDelivery, fetchScenario, fetchScenarios, fetchTour } from "./api";
import { HAPPY, ScenarioClocks, ScenarioPanel } from "./components/ScenarioPanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { RackView } from "./components/RackView";
import { FactoryPanel } from "./components/FactoryPanel";
import { DeliveryControls } from "./components/DeliveryControls";
import { DeliveryCounters } from "./components/DeliveryCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz, TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  AnyState,
  DeliveryState,
  RackAnatomy,
  ScenarioInfo,
  ScenarioResponse,
} from "./types";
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

// The landing page's hash: #scenario=<id>&step=N (or &phase=<name>), every
// part optional.
function hashParts(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.slice(1).split("&")) {
    const m = part.match(/^(scenario|step|phase)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParts();
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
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

  const [anatomy, setAnatomy] = useState<RackAnatomy | null>(null);
  const [trace, setTrace] = useState<DeliveryState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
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
  // Which trace is playing: the delivery as planned, or a failure scenario.
  const [scenario, setScenario] = useState(() => hashParts().scenario ?? HAPPY);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [fault, setFault] = useState<ScenarioResponse | null>(null);
  const failing = scenario !== HAPPY;
  const run_ = failing && fault?.scenario === scenario ? fault : null;
  // The tour narrates the planned delivery, whatever the trace page showed.
  const playingFault = failing && page !== "tour";
  const shown: AnyState[] = playingFault ? (run_?.trace ?? []) : trace;
  // A #step=/#phase= link whose trace has not arrived yet.
  const stepPending = useRef(true);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<AnyState[]>([]);
  traceRef.current = shown;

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
    Promise.all([fetchAnatomy(), fetchDelivery()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchScenarios().then(setScenarios).catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    if (!failing) return;
    let stale = false;
    fetchScenario(scenario)
      .then((r) => !stale && setFault(r))
      .catch((e) => {
        if (stale) return;
        // A mistyped deep link: fall back to the planned delivery.
        if (String(e).includes("404")) window.location.hash = "";
        else setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, scenario]); // eslint-disable-line react-hooks/exhaustive-deps

  // Apply a #step=/#phase= deep-link once, when its trace is here; a
  // reading-level refetch must not yank the cursor back.
  useEffect(() => {
    if (!stepPending.current || shown.length === 0) return;
    stepPending.current = false;
    const s = initialStepFromHash(shown);
    if (s !== null) setCursor(s);
  }, [shown]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = shown[cursor] ?? null;
  const done = cursor >= shown.length - 1 && shown.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || shown.length === 0) return;
    setCursor((c) => (c >= shown.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the factory end-to-end test) so their
      // real-world cost is visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= shown.length - 1) {
          stop();
          return shown.length - 1;
        }
        dwell.current = Math.min(shown[next]?.cycleCost ?? 1, MAX_DWELL);
        return next;
      });
    };
    const ms = Math.max(40, 600 / speedRef.current);
    timer.current = window.setInterval(tick, ms);
  }, [shown, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, shown.length - 1));
  }, [shown, stop]);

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
      const next = hashParts().scenario ?? HAPPY;
      if (next !== scenarioRef.current) {
        // A different trace: start it again, at the link's step if it has one.
        scenarioRef.current = next;
        stop();
        setScenario(next);
        stepPending.current = true;
        if (pageFromHash() !== "tour") setCursor(0);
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

  // Connections that became made while the racks were on site, for the
  // map's ledger chips (DCI-151).
  const madeOnSite = useMemo(() => madeOnSiteIds(shown, cursor), [shown, cursor]);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerRack</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Delivery
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the racks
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
            {state ? `${state.label} · ${state.location}` : "—"}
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
              // RackView draws 105 x 79: the map plus margins and labels.
              stageAspect={105 / 79}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the delivery page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <RackView
                  anatomy={anatomy}
                  active={stage.lit}
                  made={new Set(state?.madeConnections ?? [])}
                  madeOnSite={madeOnSite}
                  validated={state?.racksValidated}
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
                      Delivery trace: <strong>{state.label}</strong> · made at the
                      factory {state.connectionsMadeAtFactory} · made on
                      site {state.connectionsMadeOnSite} · in-rack made on
                      site {state.inRackConnectionsMadeOnSite}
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
            <h2>{(failing ? run_?.introTitle : intro?.title) ?? ""}</h2>
            <p>{(failing ? run_?.intro : intro?.body) ?? ""}</p>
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
                <RackView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  made={new Set(state?.madeConnections ?? [])}
                  madeOnSite={madeOnSite}
                  validated={state?.racksValidated}
                  failed={new Set(state?.failedConnections ?? [])}
                  held={new Set(state?.heldRacks ?? [])}
                  remade={new Set(state?.remadeConnections ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceHeroCounters
                specs={viz?.heroCounters}
                trace={shown}
                cursor={cursor}
              />
              <TraceViz
                viz={viz}
                trace={shown}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {run_ && <ScenarioClocks run={run_} />}
              <div className="mini an-hint">
                Highlighted blocks are the parts being worked on at this step.
                The outlined racks are built and tested at the factory, and
                the short lines at their edges are the only connections the
                site makes: power and uplinks from above, coolant from
                below. Watch the counters: connections made at the factory
                goes to 70 in one step,{" "}
                {failing
                  ? "and in-rack connections made on site stays at zero until the loose cable is reseated, then reads 1. The link that is down is drawn red and broken, the held rack has a red outline, and the reseated link turns amber. The"
                  : "connections made on site stops at 8, and in-rack connections made on site stays at zero. The"}{" "}
                counts are this drawing's; real racks carry far more cables
                than Dell has published. Click a block to
                pin what it is; the full map lives under Inside the racks.
              </div>
              <FactoryPanel />
            </div>
          </div>

          <aside className="controls">
            <ScenarioPanel scenarios={scenarios} scenario={scenario} />
            <DeliveryControls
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
            <DeliveryCounters
              state={state}
              stepIndex={cursor}
              stepCount={shown.length}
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
