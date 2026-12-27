import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchExpand, fetchHeal, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ClusterView } from "./components/ClusterView";
import { ExpandControls } from "./components/ExpandControls";
import { PoolCounters } from "./components/PoolCounters";
import { HealCard } from "./components/HealCard";
import { MovePlanner } from "./components/MovePlanner";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ClusterAnatomy, ExpandState, HealResponse, ScenarioInfo } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "expand" | "anatomy" | "components" | "usecases" | "tour" | "planner";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#planner")) return "planner";
  return "expand";
}

// Deep links into the trace, combinable with "&":
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1].toLowerCase()] = m[2];
  }
  return out;
}

function scenarioFromHash(): string | null {
  return hashParams().scenario ?? null;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParams();
  if (step !== undefined && /^\d+$/.test(step)) {
    return Math.min(Number(step), states.length - 1);
  }
  if (phase !== undefined) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

const PAGE_HASH: Record<Page, string> = {
  expand: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  planner: "planner",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages append their own
    // deep-link segments (#anatomy/<region>, #tour/<step>, #step=N). The
    // namespace page's hash is empty, so check it explicitly.
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|planner)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ClusterAnatomy | null>(null);
  const [trace, setTrace] = useState<ExpandState[]>([]);
  const [cursor, setCursor] = useState(0);
  const [viz, setViz] = useState<Viz | null>(null);
  // The heal line for the trace being played; its own route, so the page
  // still plays if it fails to load.
  const [heal, setHeal] = useState<HealResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  // The trace being played: null is the default (three nodes); any other id
  // comes from /api/scenarios or the hash, never from a constant here.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const traceRef = useRef<ExpandState[]>([]);
  traceRef.current = trace;
  const timer = useRef<number | null>(null);
  // Apply a #step=/#phase= deep link only on the first successful load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  const speedRef = useRef(speed);
  speedRef.current = speed;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The tour always narrates the default trace, so the tour page plays it
  // whatever scenario the main page was left on.
  const liveScenario = page === "tour" ? null : scenario;

  // The trace is pure data from the backend engine; fetch it once per
  // scenario and reading level and play it back here. The clock lives in the
  // frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchExpand(liveScenario), fetchScenarios()])
      .then(([an, ex, list]) => {
        setError(null);
        setAnatomy(an);
        setTrace(ex.trace);
        setViz(ex.viz ?? null);
        setScenarios(list);
        setCursor((c) => Math.min(c, ex.trace.length - 1));
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(ex.trace);
          if (start !== null) setCursor(start);
        }
      })
      .catch((e) => setError(String(e)));
    fetchHeal(liveScenario)
      .then(setHeal)
      .catch(() => setHeal(null));
  }, [level, liveScenario]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled server-side).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = trace[cursor] ?? null;
  // Matched by step and phase, so a heal answer for the trace just left is
  // never drawn on the new one.
  const healStep =
    heal?.steps.find((s) => s.step === state?.step && s.phase === state?.phase) ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (redistributing data onto the new nodes) so
      // their real-world cost is visible.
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
      if (pageFromHash() !== "expand") return;
      const next = scenarioFromHash();
      if (next !== scenarioRef.current) {
        // A new scenario is a new trace: stop, start from its first step,
        // and let the fetch apply any #phase= that came with it.
        stop();
        setCursor(0);
        hashApplied.current = false;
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

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const pickScenario = useCallback(
    (info: ScenarioInfo) => {
      stop();
      setCursor(0);
      hashApplied.current = true;
      setScenario(info.isDefault ? null : info.id);
      window.history.replaceState(
        null,
        "",
        info.isDefault ? window.location.pathname + window.location.search : `#scenario=${info.id}`,
      );
    },
    [stop],
  );
  const currentScenario =
    scenarios.find((s) => (scenario === null ? s.isDefault : s.id === scenario)) ?? null;

  // What the map draws beyond lit regions, all of it from the trace step.
  const movingNow = state?.moves.find(() => state.moving) ?? null;
  const nodesOf = (poolId: string) =>
    state?.nodePools.find((p) => p.id === poolId)?.nodeIds ?? [];
  const mapMove = movingNow
    ? { from: nodesOf(movingNow.sourcePool), to: nodesOf(movingNow.targetPool) }
    : null;
  const mapCaption = state
    ? `ONE NAMESPACE over ${state.pools} node ${state.pools === 1 ? "pool" : "pools"}` +
      (state.unprovisionedNodes > 0
        ? `; ${state.unprovisionedNodes} ${state.unprovisionedNodes === 1 ? "node" : "nodes"} in no pool (dashed)`
        : "")
    : undefined;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerScale F910</h1>
        <nav className="nav">
          <button
            className={page === "expand" ? "active" : ""}
            onClick={() => setPage("expand")}
          >
            Expansion in motion
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the cluster and the node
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
          <button
            className={page === "planner" ? "active" : ""}
            onClick={() => setPage("planner")}
          >
            Move planner
          </button>
        </nav>
        {page === "expand" && (
          <span className="sub">
            {state ? `${state.label} · t+${state.elapsedSeconds}s` : ""}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "planner" && <MovePlanner />}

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
              // ClusterView draws the map plus a margin and two caption
              // lines: (width + 5) x (height + 5 + 6.5).
              stageAspect={(tour.mapWidth + 5) / (tour.mapHeight + 11.5)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the namespace page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ClusterView
                  anatomy={anatomy}
                  active={stage.lit}
                  unprovisioned={state?.unprovisioned}
                  move={mapMove}
                  caption={mapCaption}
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
                      Expansion trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · namespaces{" "}
                      {state.namespaces} · node pools {state.pools} · nodes in
                      no pool {state.unprovisionedNodes}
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

      {page === "expand" && (
        <>
          <div className="an-hero">
            <h2>A cluster grows one node pool at a time</h2>
            {level <= 2 ? (
              <p>
                A PowerScale cluster is a group of storage computers, called
                nodes, that act as one shared drive. Inside the cluster,
                nodes are grouped into node pools: a pool is a set of nodes
                alike enough for the software, OneFS, to spread each file
                across them. Only compatible nodes can share a pool, and a
                pool needs at least three nodes. The F910 is a newer, denser
                node, two rack units tall with 24 drive bays. Added to a
                cluster of older F600 nodes it cannot join their pool, so it
                arrives as a pool of its own. A rule then decides which
                files live there. There is still one shared tree of folders,
                and no folder changes its name. The PowerScale twin shows a
                cluster where every node is the same. This twin shows what
                happens when one is not.
              </p>
            ) : (
              <p>
                OneFS groups a cluster's nodes into node pools of like
                nodes, and a file is striped and protected within one pool.
                Dell's rules for the F910, its 2U, 24-bay all-flash node:
                it is node pool compatible with the F900, and a minimum of
                three nodes is required to create a new pool. So F910s added
                to a cluster of F600s do not widen the existing pool. They
                form a second one, a SmartPools file pool policy decides
                what data it holds, and the namespace stays one. The
                PowerScale twin draws identical nodes, where growing is
                adding a node; this twin is the case it leaves out.
              </p>
            )}
            <div className="scenario-switch" role="group" aria-label="Scenario">
              {scenarios.map((s) => (
                <button
                  key={s.id}
                  aria-pressed={currentScenario?.id === s.id}
                  onClick={() => pickScenario(s)}
                >
                  {s.title}
                </button>
              ))}
              <button className="primary" onClick={() => setPage("tour")}>
                Guided tour
              </button>
            </div>
            {currentScenario && (
              <p className="mini scenario-summary">{currentScenario.summary}</p>
            )}
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <ClusterView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  unprovisioned={state?.unprovisioned}
                  move={mapMove}
                  caption={mapCaption}
                  selected={regionId}
                  onSelect={setRegionId}
                  pools={state?.nodePools}
                  phase={state?.phase}
                  heal={healStep?.pools}
                />
              )}
              {state && (
                <p className="mini stripe-key">
                  {level <= 2 ? (
                    <>
                      The small cells under each pool's nodes are one stripe:
                      one row of file pieces and protection pieces, two on
                      each node. Solid cells hold file data. The two hatched
                      cells hold parity, the spare information that rebuilds
                      lost pieces; which nodes hold it changes from one
                      stripe to the next. Parity costs one node's worth of
                      space, so the next node adds all it holds, as long as
                      the stripe can grow by two cells a node (up to nine
                      nodes). That figure is an upper bound, before metadata
                      and reserve. The thin bar under each pool's name shows
                      how full the pool is, and the white tick on it is the
                      heal line: past the tick, the pool could not rebuild
                      its protection after losing a node.
                    </>
                  ) : (
                    <>
                      One +2d:1n stripe per pool, two units per node; hatched
                      units are parity, and their place rotates between
                      stripes. The next node's gain is an upper bound, before
                      metadata and reserve: it is the whole raw node only
                      while the stripe can widen by two units per node (taken
                      to end at nine nodes). The bar under each pool is its
                      fill, and the tick is the heal line, the fill past which
                      a node loss cannot be re-protected (this twin's
                      estimate).
                    </>
                  )}
                </p>
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {state?.moving && (
                <p className="mini move-planner-link">
                  What this move costs the people reading the directory, and
                  which hours it can run:{" "}
                  <a href="#planner">open the move planner</a>.
                </p>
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
              {heal && <HealCard heal={heal} step={healStep} />}
              <div className="mini an-hint">
                {level <= 2 ? (
                  <>
                    Lit blocks are the parts involved at this step. The top
                    half of the map is the cluster and the bottom half is
                    one new node opened up. A node with a dashed outline is
                    in the cluster but in no pool. Arcs between the two
                    groups of nodes mean data is being moved. Click a block
                    to see what it is. Capacities, directory sizes and
                    times are illustrative; the hardware facts are Dell's,
                    with sources under Inside the cluster and the node.
                  </>
                ) : (
                  <>
                    Highlighted blocks are the parts involved at this step.
                    A dashed node is a cluster member in no pool; arcs
                    between the pools are the policy move in flight. The
                    steps that repay a pause are <em>join</em> and{" "}
                    <em>pool</em>: seven nodes with one pool, then seven
                    nodes with two, and the namespace count does not move.
                    Capacities, directory sizes and durations are
                    illustrative; hardware facts are sourced on the anatomy
                    page.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <ExpandControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? ""}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <PoolCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              level={level}
              heal={healStep}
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
