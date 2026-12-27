import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import { STORY_SCENARIO, fetchAnatomy, fetchCost, fetchLicence, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { LicenceCurve } from "./components/LicenceCurve";
import { LicenceCounters } from "./components/LicenceCounters";
import { LicenceControls } from "./components/LicenceControls";
import { CostTable } from "./components/CostTable";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, hostedHref } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { Assumptions, CostAnswer, LicenceResponse, LicenceState, ScenarioInfo, ServerAnatomy } from "./types";
import { Legend } from "@twinsim/twin-ui";
import { LICENCE_MAX, usd } from "./licenceCurve";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "licence" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "licence";
}

const PAGE_HASH: Record<Page, string> = {
  licence: "",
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

// #scenario=<id> picks the failure trace; #scenario=<id>&step=N or &phase=<name>
// starts it part way through.
function scenarioFromHash(): string {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m ? m[1] : STORY_SCENARIO;
}

// #licence=<dollars> sets the reader's licence (the use-case page links it).
function licenceFromHash(): number | null {
  const m = window.location.hash.match(/^#licence=(\d+(?:\.\d+)?)$/);
  return m ? Math.min(LICENCE_MAX, Number(m[1])) : null;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash.replace(/^#scenario=[a-z0-9-]+&/i, "#");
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
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure story in the URL.
    const want =
      page === "licence" && scenario !== STORY_SCENARIO ? `scenario=${scenario}` : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page, scenario]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [res, setRes] = useState<LicenceResponse | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  // The tour always narrates the story trace.
  const liveScenario = page === "tour" ? STORY_SCENARIO : scenario;
  // The reader's licence follows the trace step until they move it themselves.
  const [licence, setLicence] = useState(0);
  const [assumptions, setAssumptions] = useState<Assumptions | null>(null);
  const [answer, setAnswer] = useState<CostAnswer | null>(null);
  const pendingLicence = useRef<number | null>(licenceFromHash());
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();
  const trace: LicenceState[] = res?.trace ?? [];

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace.
  const appliedFor = useRef<string | null>(null);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<LicenceState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The story trace is pure data from the backend engine; it is played back
  // here, and the clock lives in the frontend, never in the engine.
  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchAnatomy(), fetchLicence(liveScenario)])
      .then(([an, r]) => {
        if (cancelled) return;
        setError(null);
        setAnatomy(an);
        setRes(r);
        if (appliedFor.current !== liveScenario) {
          // A new scenario brings its own assumptions; a level change does not reset the reader's.
          setAssumptions(r.assumptions);
          // The tour drives the cursor itself.
          if (page !== "tour") {
            const s = initialStepFromHash(r.trace);
            setCursor(s ?? 0);
          }
          appliedFor.current = liveScenario;
        }
      })
      .catch((e) => !cancelled && setError(String(e)));
    return () => {
      cancelled = true;
    };
    // `page` only matters through liveScenario.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the story still plays
  }, [level]);

  // Each step is a licence price: stepping moves the reader's licence to it.
  const stepLicence = trace[cursor]?.licencePerCoreYear;
  const loadedScenario = res?.scenario.id;
  useEffect(() => {
    if (stepLicence === undefined) return;
    if (pendingLicence.current !== null) {
      setLicence(pendingLicence.current);
      pendingLicence.current = null;
      return;
    }
    setLicence(stepLicence);
  }, [cursor, stepLicence, loadedScenario]);

  // The table for the reader's licence and assumptions is the engine's own
  // answer. A short delay keeps a slider drag from asking for every position.
  const costKey = assumptions ? JSON.stringify({ ...assumptions, licencePerCoreYear: licence }) : "";
  useEffect(() => {
    if (!assumptions) return;
    let cancelled = false;
    const t = window.setTimeout(() => {
      fetchCost({ ...assumptions, licencePerCoreYear: licence })
        .then((v) => !cancelled && setAnswer(v))
        .catch((e) => !cancelled && setError(String(e)));
    }, 120);
    return () => {
      cancelled = true;
      window.clearTimeout(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [costKey]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const shown = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;
  // Lines for the reader's assumptions once the engine has answered; the
  // scenario's own until then. The marker moves at once either way.
  const sameAssumptions =
    answer !== null && assumptions !== null && JSON.stringify(answer.assumptions) === JSON.stringify(assumptions);
  const lines = sameAssumptions ? answer!.lines : (res?.lines ?? []);
  const crossovers = sameAssumptions ? answer!.crossovers : (res?.crossovers ?? []);
  const basis = sameAssumptions ? answer!.basis : (res?.basis ?? null);
  const unit = basis?.workUnit ?? "unit of work";
  const edited =
    res !== null && assumptions !== null && JSON.stringify(res.assumptions) !== JSON.stringify(assumptions);
  const offStep = shown !== null && shown.licencePerCoreYear !== licence;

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

  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      window.history.replaceState(
        null,
        "",
        id === STORY_SCENARIO ? window.location.pathname + window.location.search : `#scenario=${id}`,
      );
      appliedFor.current = null;
      setScenario(id);
    },
    [stop],
  );

  // In-app hash changes (the use-case page's "Go deeper" buttons), the back
  // button, and a #step=/#phase= link typed into an open tab all change the
  // hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const typed = licenceFromHash();
      if (typed !== null) {
        stop();
        setLicence(typed);
      }
      const next = scenarioFromHash();
      if (pageFromHash() === "licence" && typed === null) setScenario(next);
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
        <h1>Dell PowerEdge R7715</h1>
        <nav className="nav">
          <button
            className={page === "licence" ? "active" : ""}
            onClick={() => setPage("licence")}
          >
            Licence and processor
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
        {page === "licence" && <span className="sub">{shown ? shown.label : "—"}</span>}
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
              // ServerView draws 105 x 57: the map plus margins and the strip.
              stageAspect={105 / 57}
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
                />
              )}
              aside={
                <>
                  {shown && (
                    <p className="tour-trace">
                      Trace: <strong>{shown.label}</strong>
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

      {page === "licence" && (
        <>
          <div className="an-hero">
            <h2>{res?.introTitle ?? ""}</h2>
            <p>{res?.intro ?? ""}</p>
            <button className="primary poweron-tour-link" onClick={() => setPage("tour")}>
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <div className="map-compact">
                  <ServerView
                    anatomy={anatomy}
                    active={new Set(shown?.activeRegions ?? [])}
                    selected={regionId}
                    onSelect={setRegionId}
                  />
                </div>
              )}
              <div className="mini an-hint">
                Highlighted blocks are the parts the step is about: the one processor, and its cooling where the
                winner is over the default heat sink&apos;s 240 W. Click a block to pin what it is.
              </div>
              {shown && (
                <div className="poweron-desc">
                  <strong>{shown.label}.</strong> {shown.description}
                </div>
              )}
              {lines.length > 0 && (
                <LicenceCurve
                  lines={lines}
                  crossovers={crossovers}
                  licence={licence}
                  unit={unit}
                  estimate={basis?.estimate ?? false}
                  onLicence={(l) => {
                    stop();
                    setLicence(l);
                  }}
                />
              )}
              <p className="mini curve-note">
                One thin line for each of the eighteen processors; the bold line is the cheapest at each licence.
                {crossovers.length > 0 && (
                  <>
                    {" "}
                    The cheapest part changes at{" "}
                    <span className="crossover-list">
                      {crossovers.map((c) => usd(c.licencePerCoreYear)).join(", ")}
                    </span>{" "}
                    a core a year, computed from the lines.
                  </>
                )}
                {basis?.estimate ? " Every figure on this chart is an estimate." : ""}
                {edited ? " Your assumptions differ from the story's, so the chart and table are yours." : ""}
                {offStep && !edited ? " The licence has been moved off the story's step." : ""}
              </p>
              <TraceViz
                viz={res?.viz ?? null}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {res && <div className="mini an-hint scenario-basis">{res.scenario.basis}</div>}
            </div>
            {answer && basis && <CostTable rows={answer.table} basis={basis} licence={answer.licencePerCoreYear} />}
            {res && res.contrast.length > 0 && (
              <section className="an-panel contrast-links">
                <h2 className="grid-title">The same socket, other questions</h2>
                {res.contrast.map((c) => (
                  <p key={c.twin} className="mini">
                    <a href={hostedHref(c.twin, c.frontendPort)}>{c.title}</a>: {c.note}
                  </p>
                ))}
              </section>
            )}
          </div>

          <aside className="controls">
            {scenarios.length > 1 && (
              <div className="an-panel">
                <label className="field">
                  Story
                  <select aria-label="Story" value={scenario} onChange={(e) => chooseScenario(e.target.value)}>
                    {scenarios.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            )}
            <div className="an-panel">
              <h2>Playback</h2>
              <div className="btnrow tw-controls-bar">
                {running ? (
                  <button className="primary" onClick={stop}>
                    Pause
                  </button>
                ) : (
                  <button className="primary" onClick={run}>
                    Run
                  </button>
                )}
                <button onClick={step}>Step</button>
                <button onClick={reset}>Reset</button>
              </div>
              <label className="field" style={{ marginTop: 10 }}>
                Speed
                <input type="range" min={1} max={20} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} />
              </label>
              <div className="phase">
                {done ? "✓ " : ""}
                {shown?.label ?? "—"}
              </div>
            </div>
            <LicenceCounters state={shown} stepIndex={cursor} stepCount={trace.length} unit={unit} />
            {assumptions && (
              <LicenceControls
                licence={licence}
                assumptions={assumptions}
                onLicence={(l) => {
                  stop();
                  setLicence(l);
                }}
                onAssumptions={setAssumptions}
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
