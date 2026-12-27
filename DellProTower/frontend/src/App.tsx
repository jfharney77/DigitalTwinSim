import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fetchAnatomy, fetchBuild, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { TowerView } from "./components/TowerView";
import { BuildControls } from "./components/BuildControls";
import { BuildCounters, FitTable, PartsTable } from "./components/BuildCounters";
import { HeatCurve } from "./components/HeatCurve";
import { CARDS, CPUS, DEFAULT_ORDER, SUPPLIES, isOrderHash, orderFromHash, orderHash } from "./order";
import { LevelControl } from "./components/LevelControl";
import { FlowLayer, FlowLegend, ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  BuildState,
  CardId,
  CpuId,
  CurvePoint,
  FitRow,
  LedgerPart,
  Order,
  OrderEcho,
  RegionOverride,
  TowerAnatomy,
  Verdict,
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

const CPU_LABEL: Record<CpuId, string> = {
  "i3-14100": "Core i3-14100",
  "i5-14500": "Core i5-14500",
  "i7-14700": "Core i7-14700",
  "ultra5-235": "Core Ultra 5 235",
  "ultra7-265": "Core Ultra 7 265",
};

const CARD_LABEL: Record<CardId, string> = {
  integrated: "No card",
  "rx-6300": "RX 6300",
  "rtx-a400": "RTX A400",
  "rx-7400": "RX 7400",
  "rtx-5060": "RTX 5060",
};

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
  const [trace, setTrace] = useState<BuildState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [matrix, setMatrix] = useState<FitRow[]>([]);
  const [parts, setParts] = useState<LedgerPart[]>([]);
  const [curve, setCurve] = useState<CurvePoint[]>([]);
  const [verdict, setVerdict] = useState<Verdict | null>(null);
  const [echo, setEcho] = useState<OrderEcho | null>(null);
  const [overrides, setOverrides] = useState<RegionOverride[]>([]);
  // The order the trace is run for: /#card=rtx-5060&supply=360 opens on one.
  const [order, setOrderState] = useState<Order>(() => orderFromHash(window.location.hash));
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
  const traceRef = useRef<BuildState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchBuild(order)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setMatrix(po.matrix);
        setParts(po.parts);
        setCurve(po.curve);
        setVerdict(po.verdict);
        setEcho(po.order);
        setOverrides(po.regions);
        setIntro({ title: po.introTitle, body: po.intro });
        // A refused order has three steps; never leave the cursor past the end.
        setCursor((c) => Math.min(c, po.trace.length - 1));
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, order]);

  // Changing the order restarts the story and writes the order into the URL.
  const setOrder = useCallback(
    (next: Order) => {
      stop();
      setCursor(0);
      setOrderState(next);
      window.history.replaceState(
        null,
        "",
        orderHash(next) || window.location.pathname + window.location.search,
      );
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

  // The tour is narrated against the default order, so opening it puts
  // that order back.
  useEffect(() => {
    if (page !== "tour") return;
    setOrderState(DEFAULT_ORDER);
  }, [page]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (office work, full load) so their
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
      if (isOrderHash(window.location.hash)) {
        setCursor(0);
        setOrderState(orderFromHash(window.location.hash));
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

  // The map is drawn for the default order; any other renames the supply,
  // processor and card blocks, and the supply's block widens with its rating.
  const shown = useMemo(
    () =>
      anatomy && overrides.length > 0 && page !== "tour"
        ? {
            ...anatomy,
            regions: anatomy.regions.map((r) => {
              const o = overrides.find((x) => x.id === r.id);
              if (!o) return r;
              // The default order's blocks keep the anatomy's leveled prose.
              const same = o.label === r.label;
              return { ...r, label: o.label, description: same ? r.description : o.description, w: o.w ?? r.w };
            }),
          }
        : anatomy,
    [anatomy, overrides, page],
  );
  const selectedRegion =
    shown?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro Tower</h1>
        <nav className="nav">
          <button
            className={page === "budget" ? "active" : ""}
            onClick={() => setPage("budget")}
          >
            The supply picks the card
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the tower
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
                      Build trace: <strong>{state.label}</strong> · DC load{" "}
                      {state.dcWatts} W of {state.psuRatingWatts} W · heat in the
                      supply {state.supplyHeatWatts} W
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
              <div className="order-settings">
                <div role="group" aria-label="Power supply">
                  {SUPPLIES.map((id) => (
                    <button
                      key={id}
                      type="button"
                      className={order.supply === id ? "active" : ""}
                      aria-pressed={order.supply === id}
                      onClick={() => setOrder({ ...order, supply: id })}
                    >
                      {id === "180" ? "180 W Bronze" : "360 W Platinum"}
                    </button>
                  ))}
                </div>
                <div role="group" aria-label="Graphics card">
                  {CARDS.map((id) => (
                    <button
                      key={id}
                      type="button"
                      className={order.card === id ? "active" : ""}
                      aria-pressed={order.card === id}
                      onClick={() => setOrder({ ...order, card: id })}
                    >
                      {CARD_LABEL[id]}
                    </button>
                  ))}
                </div>
                <label className="order-cpu">
                  Processor
                  <select
                    value={order.cpu}
                    onChange={(e) => setOrder({ ...order, cpu: e.target.value as CpuId })}
                  >
                    {CPUS.map((id) => (
                      <option key={id} value={id}>
                        {CPU_LABEL[id]}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              {verdict && !verdict.fits && (
                <p className="mini order-refused" role="status">
                  Order refused: {verdict.reason}. Nothing is powered on.
                </p>
              )}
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
              <PartsTable parts={parts} verdict={verdict} />
              <HeatCurve curve={curve} state={state} order={echo} />
              <FitTable rows={matrix} order={echo} />
              <div className="mini an-hint">
                Highlighted blocks are the parts drawing power at this step.
                The bar inside the supply is the DC load against its rating,
                and the supply's block is drawn in proportion to that rating.
                Change the supply, the card or the processor above to run
                another order. Click a block to pin what it is; the full walk
                is under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <BuildControls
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
            <BuildCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              order={echo}
              verdict={verdict}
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
