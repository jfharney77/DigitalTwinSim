import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  SCENARIO_IDS,
  fetchAnatomy,
  fetchWatts,
  fetchScenarios,
  fetchTour,
  fetchCounterfactual,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CapacityPage } from "./components/CapacityPage";
import { CapPlanPage } from "./components/CapPlanPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { NodeView } from "./components/NodeView";
import { WattsControls } from "./components/WattsControls";
import { WattsCounters } from "./components/WattsCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Counterfactual, ScenarioInfo, WattsState, NodeAnatomy, } from "./types";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour" | "compare" | "capplan" | "capacity";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  if (h.startsWith("#capplan")) return "capplan";
  if (h.startsWith("#capacity")) return "capacity";
  return "poweron";
}

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  compare: "compare",
  capplan: "capplan",
  capacity: "capacity",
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

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// The starting cursor a #step=/#phase= link names, or null when it names none.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  if (p.step && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  // Which trace plays: the happy path, or the failure scenario (#scenario=).
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const pageRef = useRef(page);
  pageRef.current = page;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in the
    // address, so the link still names what is on screen.
    const want =
      page === "poweron" && scenarioRef.current !== DEFAULT_SCENARIO
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = PAGE_HASH[page]
      ? h.startsWith(`#${PAGE_HASH[page]}`)
      : !/^#(anatomy|components|usecases|tour|compare|capplan|capacity)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<NodeAnatomy | null>(null);
  const [trace, setTrace] = useState<WattsState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  // The fault and swap are a what-if against NVIDIA's datasheet; the server
  // sends the wording and the page shows it above the fold (DCI-020).
  const [premise, setPremise] = useState<{
    title: string;
    body: string;
    caption: string;
    source: { label: string; url: string } | null;
  } | null>(null);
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
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace
  // and starts from its own first step (or the step its link names).
  const appliedFor = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<WattsState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The tour narrates the happy path, and the side-by-side map compares the
  // two designs on it, so both always play that trace.
  const liveScenario =
    page === "tour" || page === "compare" ? DEFAULT_SCENARIO : scenario;

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the happy path still plays
  }, [level]);

  // The picker: a new scenario is a new trace, so playback stops and the
  // address names it.
  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      window.history.replaceState(
        null,
        "",
        id === DEFAULT_SCENARIO
          ? window.location.pathname + window.location.search
          : `#scenario=${id}`,
      );
      setScenario(id);
    },
    [stop],
  );

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let stale = false;
    Promise.all([fetchAnatomy(), fetchWatts(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setPremise(
          po.premise
            ? {
                title: po.premiseTitle ?? "",
                body: po.premise,
                caption: po.heroCaption ?? "",
                source: po.premiseSource ?? null,
              }
            : null,
        );
        if (appliedFor.current !== liveScenario) {
          const first = appliedFor.current === null;
          appliedFor.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (pageRef.current === "tour") {
            // The tour owns the cursor while its page is open.
          } else if (s !== null) setCursor(s);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, liveScenario]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  // The counterfactual's map is fetched the first time the side-by-side
  // view opens (and again on a level change). It carries no trace: both
  // panes read the one cursor below.
  const [cf, setCf] = useState<Counterfactual | null>(null);
  const cfWanted = page === "compare" || cf !== null;
  useEffect(() => {
    if (!cfWanted) return;
    fetchCounterfactual()
      .then(setCf)
      .catch((e) => setError(String(e)));
  }, [level, cfWanted]);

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
      // Linger on the long stage (the module swap) so its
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
      const nextPage = pageFromHash();
      setPage(nextPage);
      if (nextPage === "poweron") {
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

  const rackFill = state
    ? {
        racked: state.nodesRacked,
        online: state.nodesOnline,
        watts: state.rackWatts,
        budget: state.budgetWatts,
      }
    : undefined;

  // The comparison node's rack, from the trace's own cf fields. Once the
  // rack is filled it holds the comparison node's count within the budget.
  const cfRackFill = state
    ? {
        racked: state.nodesRacked > 1 ? state.cfNodesWithinBudget : state.nodesRacked,
        online: state.cfNodesOnline,
        watts: state.cfRackWatts,
        budget: state.budgetWatts,
      }
    : undefined;

  const selectedRegion =
    (page === "compare" ? cf?.anatomy.regions.find((r) => r.id === regionId && r.kind !== "ghost") : null) ??
    anatomy?.regions.find((r) => r.id === regionId) ??
    null;

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA Grace CPU Superchip</h1>
        <nav className="nav">
          <button
            className={page === "poweron" || page === "compare" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            Memory on the module
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the node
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
            className={page === "capplan" ? "active" : ""}
            onClick={() => setPage("capplan")}
          >
            Cap or count
          </button>
          <button
            className={page === "capacity" ? "active" : ""}
            onClick={() => setPage("capacity")}
          >
            Memory per core
          </button>
          <button
            className={page === "tour" ? "active" : ""}
            onClick={() => setPage("tour")}
          >
            Guided tour
          </button>
        </nav>
        {(page === "poweron" || page === "compare") && (
          <span className="sub">
            {state ? state.label : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "capplan" && <CapPlanPage />}
      {page === "capacity" && <CapacityPage />}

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
              // NodeView draws 105 x 65: the map plus its margins.
              stageAspect={105 / 65}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the landing page plays.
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
                  rack={rackFill}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong> · node{" "}
                      {state.coresWatts} + {state.memoryWatts} +{" "}
                      {state.restWatts} = {state.nodeWatts} W · with DIMMs{" "}
                      {state.cfNodeWatts} W · DIMM slots {state.dimmSlots} ·
                      rack {state.rackWatts.toLocaleString("en-US")} /{" "}
                      {state.budgetWatts.toLocaleString("en-US")} W ·{" "}
                      nodes at load {state.nodesOnline} (figures illustrative)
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

      {(page === "poweron" || page === "compare") && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            {premise && (
              <p className="premise-note">
                <strong>{premise.title}.</strong> {premise.body}
                {premise.source && (
                  <>
                    {" "}
                    <a href={premise.source.url} target="_blank" rel="noreferrer">
                      NVIDIA&apos;s datasheet
                    </a>
                  </>
                )}
              </p>
            )}
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="poweron-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "poweron" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>
            {/* The rack steps: the trace runs every node flat out. */}
            {(state?.phase === "fill" || state?.phase === "budget") && (
              <>
                {" "}
                <button className="poweron-tour-link" onClick={() => setPage("capplan")}>
                  Cap the nodes instead?
                </button>
              </>
            )}
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && page === "compare" && cf && (
                <CompareView
                  stepIndex={cursor}
                  stepCount={trace.length}
                  stepLabel={state?.label}
                  note={cf.note}
                  selected={regionId}
                  left={{
                    title: cf.baseTitle,
                    regions: anatomy.regions,
                    map: (
                      <NodeView
                        anatomy={anatomy}
                        active={new Set(state?.activeRegions ?? [])}
                        selected={regionId}
                        onSelect={setRegionId}
                        rack={rackFill}
                        overlay={
                          <DiffOutline
                            regions={anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                  right={{
                    title: cf.title,
                    regions: cf.anatomy.regions,
                    map: (
                      <NodeView
                        anatomy={cf.anatomy}
                        active={counterfactualActive(state?.activeRegions ?? [], cf.litWith)}
                        selected={regionId}
                        onSelect={setRegionId}
                        rack={cfRackFill}
                        moduleCaption={cf.moduleCaption}
                        overlay={
                          <DiffOutline
                            regions={cf.anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={2.5}
                          />
                        }
                      />
                    ),
                  }}
                />
              )}
              {anatomy && page !== "compare" && (
                <NodeView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  rack={rackFill}
                  // The step's watts, drawn on the parts (DCI-316).
                  ledger={state ?? undefined}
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
              {page !== "compare" && <div className="mini an-hint">
                Highlighted blocks are the parts at work at this step. The
                faint outline is the processor module: both processors, the
                link between them and all of the memory are inside it, and
                nothing in the node is a memory slot. The two dashed boxes
                under the module mark where DIMM slots would be on the same
                node built the other way. They are not part of this node and
                never light. The strip below is the
                rack: each tick is a mounting position, filled when a node
                is racked and bright when it is at load, beside a bar of the
                power budget in use. Each memory bank shows its watts over a
                dashed bar of the same bank as DIMMs, the band between a bank
                and its processor is as tall as the bandwidth it carries, and
                the strip on the module&apos;s top edge splits the node&apos;s
                watts into cores, memory and the rest, with a dashed length
                for the extra the memory would draw in DIMM slots. On the
                rack, the solid mark is how many nodes fit the budget, the
                dashed mark is how many would fit with DIMMs, and the hatched
                positions are the difference. Every DIMM figure is this
                twin&apos;s yardstick, computed from NVIDIA&apos;s one-fifth
                claim. The counters to watch are DIMM slots
                and upgradable memory, both computed and both zero, and
                nodes within the budget for this design and for the same
                node with DIMMs. The power ratio is NVIDIA&apos;s claim; the
                rack, the fault and the timings are illustrative. Click a
                block to pin what it is; the full tour lives under Guided
                tour.
              </div>}
            </div>
          </div>

          <aside className="controls">
            <WattsControls
              // The side-by-side map plays the happy path only, so it
              // offers no scenario to pick.
              scenarios={page === "compare" ? [] : scenarios}
              scenarioId={page === "compare" ? DEFAULT_SCENARIO : scenario}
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
            <WattsCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              heroCaption={premise?.caption}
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
