import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import {
  DEFAULT_SCENARIO,
  fetchAnatomy,
  fetchIndex,
  fetchScenarios,
  fetchTour,
  fetchCounterfactual,
} from "./api";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import type { Counterfactual } from "./types";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { IndexPathView } from "./components/IndexPathView";
import { blindSummary } from "./blindWedges";
import { IndexControls } from "./components/IndexControls";
import { IndexCounters } from "./components/IndexCounters";
import { HostRiskPanel } from "./components/HostRiskPanel";
import { CadencePanel } from "./components/CadencePanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  IndexAnatomy,
  ClusterLedger,
  IndexState,
  CadencePlan,
  HostRisk,
  ScenarioInfo,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "index" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "index";
}

const PAGE_HASH: Record<Page, string> = {
  index: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  compare: "compare",
};

// Deep-link into the guided tour: /#tour/<stepId>. Read once, at load.
function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
// Either can follow a scenario: #scenario=index-lost&phase=fallback.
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

// The bulk permission change (DCI-328): the index is intact throughout.
const BURST_SCENARIO = "bulk-acl";

// #scenario=<id> picks an index-lost trace (DCI-245). An id the backend does
// not know is answered with a 404, which the page shows.
function scenarioFromHash(): string {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m ? m[1] : DEFAULT_SCENARIO;
}

// The map labels the tree walk "never made", which stops being true once the
// index is lost.
function walkIsReal(anatomy: IndexAnatomy): IndexAnatomy {
  return {
    ...anatomy,
    regions: anatomy.regions.map((r) =>
      r.id === "tree-walk" ? { ...r, label: "Tree walk across every cluster" } : r,
    ),
  };
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [hostRisk, setHostRisk] = useState<HostRisk | null>(null);
  const [cadence, setCadence] = useState<CadencePlan | null>(null);
  // The tour and the side-by-side view are about the main trace.
  const liveScenario = page === "index" ? scenario : DEFAULT_SCENARIO;
  const burstRun = liveScenario === BURST_SCENARIO;
  const lossRun = liveScenario !== DEFAULT_SCENARIO && !burstRun;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|compare)/.test(h);
    if (!onPage)
      window.location.hash =
        page === "index" && scenario !== DEFAULT_SCENARIO
          ? `scenario=${scenario}`
          : want;
    document.body.classList.add("dell-body");
  }, [page, scenario]);

  const [anatomy, setAnatomy] = useState<IndexAnatomy | null>(null);
  const [trace, setTrace] = useState<IndexState[]>([]);
  const [clusters, setClusters] = useState<ClusterLedger[]>([]);
  const [question, setQuestion] = useState("");
  const [schedule, setSchedule] = useState("");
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
  const hashApplied = useRef<string | null>(null);
  const liveRef = useRef(liveScenario);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<IndexState[]>([]);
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
    // A different scenario is a different trace: stop, and start it over. The
    // tour sets its own cursor, so leave that one alone.
    if (liveRef.current !== liveScenario) {
      liveRef.current = liveScenario;
      stop();
      setTrace([]);
      if (page !== "tour") setCursor(0);
    }
    Promise.all([fetchAnatomy(), fetchIndex(liveScenario)])
      .then(([an, po]) => {
        if (stale) return;
        setError(null);
        setHostRisk(po.indexHost ?? null);
        setCadence(po.cadence ?? null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setClusters(po.clusters);
        setQuestion(po.question);
        setSchedule(po.schedule);
        setIntro({ title: po.introTitle, body: po.intro });
        if (hashApplied.current !== liveScenario) {
          hashApplied.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario, stop]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the main trace still plays
  }, [level]);

  const chooseScenario = (id: string) => {
    window.location.hash = id === DEFAULT_SCENARIO ? "" : `scenario=${id}`;
    setScenario(id);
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

  const state = trace[cursor] ?? null;
  // What is lit in the other design's pane: what the trace lights, plus each
  // promoted part whose litWith regions are lit, minus the parts that design
  // does not have (they are dashed there and stay dark).
  const cfActive = new Set(
    [...counterfactualActive(state?.activeRegions ?? [], cf?.litWith)].filter(
      (id) => cf?.anatomy.regions.find((r) => r.id === id)?.kind !== "ghost",
    ),
  );
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (the first full index build) so their real
      // cost is visible.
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
      if (next === "index") setScenario(scenarioFromHash());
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
        <h1>Dell PowerScale MetadataIQ</h1>
        <nav className="nav">
          <button
            className={page === "index" || page === "compare" ? "active" : ""}
            onClick={() => setPage("index")}
          >
            Index and query
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The metadata path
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
        {(page === "index" || page === "compare") && (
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
              // IndexPathView draws 105 x 73: the map plus margins and labels.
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
                <IndexPathView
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
                      Trace: <strong>{state.label}</strong> · documents in the
                      index {state.docsInIndexK.toLocaleString("en-US")} K ·
                      index age{" "}
                      {state.indexAgeMinutes === null
                        ? "no index yet"
                        : `${state.indexAgeMinutes} min`}{" "}
                      · directories walked by the query{" "}
                      {state.directoriesWalkedByQuery}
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

      {(page === "index" || page === "compare") && (
        <>
          <div className="an-hero">
            <h2>
              {burstRun
                ? "One command, and a part of the index three hours old"
                : lossRun
                  ? "What losing the index host costs"
                  : intro?.title ?? ""}
            </h2>
            <p>
              {burstRun
                ? "The index is intact here. An administrator changes the permissions on every entry of one cluster, the next export has to send nearly the whole path, and the ticks that fire meanwhile find the job busy. Below the trace, a planner works out what the 30-minute schedule buys and what a different one would."
                : lossRun
                ? "The index answers questions without opening a directory on any cluster, but it lives on a host of its own. Here that host's disk fails. How long the directory walk is back depends on whether there was a backup or a second copy."
                : intro?.body ?? ""}
            </p>
            <button
              className="primary poweron-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="poweron-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "index" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>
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
                        <IndexPathView
                          anatomy={anatomy}
                          active={new Set(state?.activeRegions ?? [])}
                          selected={regionId}
                          onSelect={setRegionId}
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
                        <IndexPathView
                          anatomy={cf.anatomy}
                          active={cfActive}
                          selected={regionId}
                          onSelect={setRegionId}
                          captions={cf.captions}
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
                <IndexPathView
                  anatomy={lossRun ? walkIsReal(anatomy) : anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  // The wedges assume one age for all three clusters, which
                  // the bulk permission change breaks; its table shows each.
                  blind={state && !burstRun ? { clusters, trace, step: state } : undefined}
                />
              )}
              {state && page !== "compare" && !burstRun && (
                <p className="mini blind-note">
                  {blindSummary(clusters, trace, state).join(" ")} The change
                  rates and the export rate behind these are this twin's
                  illustrative values, not Dell figures. One turn of the clock
                  on the index is an hour.
                </p>
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                  {(state.phase === "drift" || state.phase === "steady") && !burstRun && (
                    <>
                      {" "}
                      <a className="sizing-link cadence-link" href={`#scenario=${BURST_SCENARIO}`}>
                        What the 30-minute schedule buys, and what a burst does to it
                      </a>
                    </>
                  )}
                  {state.phase === "baseline" && (
                    <>
                      {" "}
                      <a className="sizing-link" href="#usecases/sizing">
                        Size the index before the first build
                      </a>
                    </>
                  )}
                </div>
              )}
              {hostRisk && lossRun && <HostRiskPanel risk={hostRisk} />}
              {cadence && burstRun && page !== "compare" && (
                <CadencePanel initial={cadence} state={state} />
              )}
              {question && (
                <details className="sql-block">
                  <summary>The question this trace asks</summary>
                  <pre>{question}</pre>
                </details>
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
                Highlighted blocks are the parts doing work at this step.{" "}
                {lossRun
                  ? "The dashed bar along the bottom is the tree walk. It lights when a question is asked and the index is empty."
                  : "Watch the network strip in the middle: it lights only while metadata is crossing to the index, and it stays dark when the question is asked. The dashed bar along the bottom is the tree walk; no step lights it."}{" "}
                The three clusters are
                drawn cycling together so the trace can be read; each
                really runs its own schedule. Field names in the question
                are from Dell's schema table and the syntax is
                illustrative. Click a block to pin what it is; the full map
                lives under The metadata path.
              </div>
            </div>
          </div>

          <aside className="controls">
            {page === "index" && scenarios.length > 0 && (
              <div className="an-panel scenario-pick">
                <h2>Scenario</h2>
                <label className="field">
                  What happens to the index
                  <select
                    value={scenario}
                    onChange={(e) => chooseScenario(e.target.value)}
                  >
                    {scenarios.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="mini">
                  {scenarios.find((s) => s.id === scenario)?.summary}
                </div>
              </div>
            )}
            <IndexControls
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
            <IndexCounters
              state={state}
              clusters={clusters}
              schedule={schedule}
              stepIndex={cursor}
              stepCount={trace.length}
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
                  kindLabel={(k) =>
                    lossRun && k === "ghost"
                      ? "tree walk"
                      : (KIND_LABEL as Record<string, string>)[k] ?? k
                  }
                />
              </section>
            )}
          </aside>
        </>
      )}
    </div>
  );
}
