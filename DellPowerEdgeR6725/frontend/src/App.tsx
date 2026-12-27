import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchCooling, fetchNearest, fetchOptions, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { OrderControls } from "./components/OrderControls";
import { CoolingCounters, VerdictGrid } from "./components/CoolingCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { verdictGlyphs } from "./verdictGlyphs";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { CoolingState, NearestResponse, Options, Order, OrderRequest, ServerAnatomy } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "cooling" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "cooling";
}

const PAGE_HASH: Record<Page, string> = {
  cooling: "",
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

// #order=<cpu>/<chassis>/<ashrae> opens the trace page on that order (the
// use-case page's "Play this order" writes it). Ids are checked by the
// backend: an unknown one is a 404 the page shows as an error.
function orderFromHash(): OrderRequest | null {
  const m = window.location.hash.match(/^#order=([A-Za-z0-9]+)\/([a-z0-9-]+)\/(A[234])$/);
  return m ? { cpu: m[1], chassis: m[2], ashrae: m[3] } : null;
}

function sameOrder(a: OrderRequest | null, b: OrderRequest | null): boolean {
  return !!a && !!b && a.cpu === b.cpu && a.chassis === b.chassis && a.ashrae === b.ashrae;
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

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<CoolingState[]>([]);
  const [options, setOptions] = useState<Options | null>(null);
  // The order picked on the page; null until options arrive or a hash names one.
  const [picked, setPicked] = useState<OrderRequest | null>(orderFromHash);
  const [order, setOrder] = useState<Order | null>(null);
  const [nearest, setNearest] = useState<NearestResponse | null>(null);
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
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<CoolingState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  useEffect(() => {
    fetchOptions()
      .then(setOptions)
      .catch((e) => setError(String(e)));
  }, []);

  const defaultOrder: OrderRequest | null = options
    ? { cpu: options.defaultCpu, chassis: options.defaultChassis, ashrae: options.defaultAshrae }
    : null;
  const current: OrderRequest | null = picked ?? defaultOrder;
  // The default order is a GET (snapshotted on the hosted build); any other
  // is a POST. The key keeps the effect from refetching on identity changes.
  const isDefault = picked === null || sameOrder(picked, defaultOrder);
  const orderKey = isDefault ? "" : `${picked!.cpu}/${picked!.chassis}/${picked!.ashrae}`;

  // The trace is pure data from the backend engine; fetch it per order and
  // play it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchCooling(isDefault ? null : picked)])
      .then(([an, po]) => {
        setError(null);
        setAnatomy(an);
        setOrder(po.order);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, orderKey]);

  // The nearest air orders for the same order: a second search of the same
  // tables. The trace does not wait for it, and a failure leaves the list out.
  useEffect(() => {
    let live = true;
    fetchNearest(isDefault ? null : picked)
      .then((n) => live && setNearest(n))
      .catch(() => live && setNearest(null));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, orderKey]);

  const pickOrder = useCallback(
    (o: OrderRequest) => {
      stop();
      setCursor(0);
      setPicked(o);
      window.history.replaceState(null, "", `#order=${o.cpu}/${o.chassis}/${o.ashrae}`);
    },
    [stop],
  );

  // The tour narrates the default order: opening it puts that order back.
  useEffect(() => {
    if (page === "tour" && !isDefault) setPicked(null);
  }, [page, isDefault]);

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
      // Linger on long stages (the kernel sorting pages) so their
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
      const named = orderFromHash();
      if (named) {
        stop();
        setCursor(0);
        setPicked(named);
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

  // What the map draws for this order at this step: the coolant path once
  // DLC modules are fitted, the air arrows by the air's share of the heat,
  // and the tube route faint on an order with no liquid.
  const liquid = (state?.coldPlates ?? 0) > 0;
  const mapPaths = {
    liquid,
    airShare:
      state && state.systemWatts > 0 ? state.heatToAirWatts / state.systemWatts : 0,
    absent: new Set(
      order && !order.dlcRequired
        ? (anatomy?.regions ?? []).filter((r) => r.kind === "coolant").map((r) => r.id)
        : [],
    ),
  };

  // Dell's verdict as marks on the trace page's map. Every value is the
  // order's, the options' or this step's; the tour's map stays as it was.
  const klass = options?.classes.find((c) => c.id === order?.ashrae);
  const verdictMarks =
    order && options && klass
      ? verdictGlyphs(order, {
          heatsinkLineW: options.storeHeatsinkLineWatts,
          classMinC: klass.minC,
          coldPlates: state?.coldPlates ?? 0,
        })
      : undefined;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerEdge R6725</h1>
        <nav className="nav">
          <button
            className={page === "cooling" ? "active" : ""}
            onClick={() => setPage("cooling")}
          >
            Processor and cooling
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
        {page === "cooling" && (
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
              // ServerView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the trace page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ServerView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  {...mapPaths}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · draw{" "}
                      {state.systemWatts.toLocaleString("en-US")} W · to liquid{" "}
                      {state.heatToLiquidWatts.toLocaleString("en-US")} W · to
                      air {state.heatToAirWatts.toLocaleString("en-US")} W
                      (non-processor watts illustrative)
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

      {page === "cooling" && (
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
                <ServerView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  {...mapPaths}
                  verdict={verdictMarks}
                />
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
                Highlighted blocks are the parts doing work at this step.
                The dashed arrows are the air, front to rear, drawn more
                strongly the more of the heat it carries. On an order that
                needs liquid the solid line is the coolant, from the two cold
                plates to the rear, and the tube route is drawn faint and
                dotted on an order that does not. Where Dell&apos;s cell says
                Require DLC and no module is fitted yet, the coolant route is
                dashed. The ruler under the map is the inlet air: the grey
                band is the room class, the tick is the limit in Dell&apos;s
                cell, and hatching marks degrees the cell takes from the
                class. The bar on each processor is its TDP against the
                {options ? ` ${options.storeHeatsinkLineWatts} W ` : " "}
                line on Dell&apos;s UK store heat-sink label, and the fan wall
                is tinted by the fan type the cell names (S, V or P). Click a
                block to pin what it is; the full tour lives under Guided
                tour.
              </div>
            </div>
            {order && options && current && (
              <VerdictGrid
                order={order}
                options={options}
                current={current}
                onOrder={pickOrder}
              />
            )}
          </div>

          <aside className="controls">
            {current && (
              <OrderControls
                options={options}
                order={current}
                onOrder={pickOrder}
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
            )}
            <CoolingCounters
              order={order}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              nearest={
                nearest && order && nearest.cpu === order.cpuModel &&
                nearest.chassis === order.chassisId && nearest.ashrae === order.ashrae
                  ? nearest
                  : null
              }
              onOrder={pickOrder}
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
