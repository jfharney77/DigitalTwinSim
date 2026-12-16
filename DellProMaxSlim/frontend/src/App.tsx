import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchAnatomy, fetchBudget, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { TowerView } from "./components/TowerView";
import { BudgetControls } from "./components/BudgetControls";
import { BudgetCounters, BuildMatrix, SmallSupplyPanel } from "./components/BudgetCounters";
import { LevelControl } from "./components/LevelControl";
import { FlowLayer, FlowLegend, ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TurboSection } from "./components/TurboSection";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BudgetState,
  BuildRow,
  BuildSummary,
  CoolerSetting,
  RailSetting,
  SupplySetting,
  SupplyUnit,
  TowerAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "budget" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "budget";
}

const PAGE_HASH: Record<Page, string> = {
  budget: "",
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

// /#supply=260 opens the budget page on the manual's smaller unit.
function supplyFromHash(): SupplySetting {
  return window.location.hash === "#supply=260" ? "260" : "360";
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

  const [anatomy, setAnatomy] = useState<TowerAnatomy | null>(null);
  const [trace, setTrace] = useState<BudgetState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [matrix, setMatrix] = useState<BuildRow[]>([]);
  const [summary, setSummary] = useState<BuildSummary | null>(null);
  // The two settings the trace is run under.
  const [cooler, setCooler] = useState<CoolerSetting>("125");
  const [rail, setRail] = useState<RailSetting>("one-rail");
  const [supply, setSupply] = useState<SupplySetting>(supplyFromHash);
  const [supplyUnit, setSupplyUnit] = useState<SupplyUnit | undefined>(undefined);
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
  const traceRef = useRef<BudgetState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchBudget(cooler, rail, supply)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setMatrix(po.matrix);
        setSummary(po.summary);
        setSupplyUnit(po.supplyUnit);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, cooler, rail, supply]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  // The tour is narrated against the default settings, so opening it puts
  // them back.
  useEffect(() => {
    if (page !== "tour") return;
    setCooler("125");
    setRail("one-rail");
    setSupply("360");
  }, [page]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the hours of rendering) so their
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
      if (window.location.hash === "#supply=260") setSupply("260");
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

  // The map is drawn for the 360 W unit; another unit renames its own blocks.
  const shown = useMemo(
    () =>
      anatomy && supplyUnit
        ? {
            ...anatomy,
            regions: anatomy.regions.map((r) => ({
              ...r,
              ...supplyUnit.regions.find((o) => o.id === r.id),
            })),
          }
        : anatomy,
    [anatomy, supplyUnit],
  );
  const selectedRegion =
    shown?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro Max Slim</h1>
        <nav className="nav">
          <button
            className={page === "budget" ? "active" : ""}
            onClick={() => setPage("budget")}
          >
            Three ceilings
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the workstation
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
        {page === "budget" && (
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
              // TowerView draws 105 x 71: the map plus margins and labels.
              stageAspect={105 / 71}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the budget page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <TowerView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  load={state ? state.dcWatts / state.psuRatingWatts : 0}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Budget trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · headroom{" "}
                      {state.headroomWatts} W · processor {state.cpuWatts} W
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

      {page === "budget" && (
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
              <div className="slim-settings">
                <div role="group" aria-label="Processor cooler">
                  {([["125", "125 W cooler"], ["65", "65 W cooler"]] as const).map(([id, text]) => (
                    <button
                      key={id}
                      type="button"
                      className={cooler === id ? "active" : ""}
                      aria-pressed={cooler === id}
                      onClick={() => setCooler(id)}
                    >
                      {text}
                    </button>
                  ))}
                </div>
                <div role="group" aria-label="Processor rail feed (assumed)">
                  {([["one-rail", "Processor on one rail"], ["two-rail", "Processor on two rails"]] as const).map(([id, text]) => (
                    <button
                      key={id}
                      type="button"
                      className={rail === id ? "active" : ""}
                      aria-pressed={rail === id}
                      onClick={() => setRail(id)}
                    >
                      {text}
                    </button>
                  ))}
                </div>
                <div role="group" aria-label="Power supply">
                  {([["360", "360 W supply"], ["260", "260 W supply"]] as const).map(([id, text]) => (
                    <button
                      key={id}
                      type="button"
                      className={supply === id ? "active" : ""}
                      aria-pressed={supply === id}
                      onClick={() => {
                        setSupply(id);
                        window.history.replaceState(
                          null,
                          "",
                          id === "260" ? "#supply=260" : window.location.pathname + window.location.search,
                        );
                      }}
                    >
                      {text}
                    </button>
                  ))}
                </div>
              </div>
              {supplyUnit && <p className="mini">{supplyUnit.name}: not on the US configurator.</p>}
              {error && <div className="mini an-error">{error}</div>}
              {shown && (
                <TowerView
                  anatomy={shown}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  load={state ? state.dcWatts / state.psuRatingWatts : 0}
                  overlay={
                    <FlowLayer
                      paths={shown.flowPaths}
                      state={state}
                      trace={trace}
                      offset={2.5}
                    />
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
              )}
              {state && (
                <div className="poweron-desc">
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
              {supplyUnit && <SmallSupplyPanel unit={supplyUnit} />}
              <TurboSection level={level} supply={supply} />
              <BuildMatrix rows={matrix} summary={summary} supplyUnit={supplyUnit} />
              <div className="mini an-hint">
                Highlighted blocks are the parts drawing power at this step.
                The bar inside the supply is the DC load against {supplyUnit?.ratingWatts ?? 360} W. The
                settings above change what holds the processor. On the 360 W
                unit the cooler decides the watts after hours and the rail
                feed, which Dell does not publish, decides the burst; on the
                260 W unit the total decides first. Click a block
                to pin what it is; the full walk is under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <BudgetControls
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
            <BudgetCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              supplyUnit={supplyUnit}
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
                  regions={shown?.regions ?? []}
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
