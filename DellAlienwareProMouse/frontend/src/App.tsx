import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchClick, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { MouseView } from "./components/MouseView";
import { ClickControls } from "./components/ClickControls";
import { ClickCounters } from "./components/ClickCounters";
import { ClaimsPage } from "./components/ClaimsPage";
import { formatDrain, formatHours, formatMs, formatRate } from "./clickGeometry";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ClickState, MotionCell, MouseAnatomy, MouseFigures, RateRow } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "claims" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#claims")) return "claims";
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
  claims: "claims",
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

// #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&step=N. All of
// them fall through pageFromHash() and land on the default page.
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function scenarioFromHash(): string | null {
  return hashParams().scenario ?? null;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const params = hashParams();
  if (params.step !== undefined && /^\d+$/.test(params.step)) {
    return Math.min(Number(params.step), states.length - 1);
  }
  if (params.phase !== undefined) {
    const i = states.findIndex((s) => s.phase === params.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

// In the tour the moving dashes are the trace's flow path, limited to what
// the beat has lit, so a beat about something else does not draw it.
function flowOnStage(state: ClickState | null, lit: Set<string>): Set<string> {
  return new Set((state?.flowRegions ?? []).filter((id) => lit.has(id)));
}

export function App() {
  // Deep-linkable pages: /#claims, /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the click page keeps the chosen rate in the URL.
    const want =
      page === "day" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = PAGE_HASH[page]
      ? h.startsWith(`#${PAGE_HASH[page]}`)
      : !/^#(claims|anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<MouseAnatomy | null>(null);
  const [trace, setTrace] = useState<ClickState[]>([]);
  // Which report rate plays on the click page (#scenario=<id>); null is the
  // default, 4 kHz wireless.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [figures, setFigures] = useState<MouseFigures | null>(null);
  const [rates, setRates] = useState<RateRow[]>([]);
  const [motion, setMotion] = useState<MotionCell[]>([]);
  const [estimateNote, setEstimateNote] = useState("");
  const [widthNote, setWidthNote] = useState("");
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
  const traceRef = useRef<ClickState[]>([]);
  traceRef.current = trace;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The tour's cursor indexes the default trace, so it never sees a scenario.
  const liveScenario = page === "tour" ? null : scenario;
  const loadedScenario = useRef<string | null | undefined>(undefined);

  // The trace is pure data from the backend engine; fetch it and play it
  // back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchClick(liveScenario)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setFigures(po.figures);
        setRates(po.rates);
        setMotion(po.motion);
        setEstimateNote(po.estimateNote);
        setWidthNote(po.widthNote);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        } else if (loadedScenario.current !== liveScenario) {
          // Every rate's trace has the same seven steps, so a change of
          // rate keeps the reader on the step they were reading.
          setCursor((c) => Math.min(c, po.trace.length - 1));
        }
        loadedScenario.current = liveScenario;
      })
      .catch((e) => setError(String(e)));
  }, [level, liveScenario]);

  const chooseRate = useCallback((id: string | null) => {
    setScenario(id);
    window.history.replaceState(
      null,
      "",
      id ? `#scenario=${id}` : window.location.pathname + window.location.search,
    );
  }, []);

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
      // Linger on the step that carries the idea (the wait for the next report).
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
      if (pageFromHash() === "day") {
        const next = scenarioFromHash();
        if (next !== scenarioRef.current) setScenario(next);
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

  return (
    <div className="app dell">
      <header>
        <h1>Alienware Pro Wireless Gaming Mouse</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One click
          </button>
          <button
            className={page === "claims" ? "active" : ""}
            onClick={() => setPage("claims")}
          >
            Dell's figures
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            The map
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Features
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
        {page === "day" && (
          <span className="sub">
            {state ? `${formatRate(state.rateHz)} ${state.link} · ${state.label}` : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "claims" && <ClaimsPage />}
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
              // MouseView draws 105 x 63: the map plus margins and labels.
              stageAspect={105 / 63}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the day page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <MouseView
                  anatomy={anatomy}
                  active={stage.lit}
                  flow={flowOnStage(state, stage.lit)}
                  state={state}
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
                      Click trace: <strong>{state.label}</strong> · average wait{" "}
                      {formatMs(state.waitMs)} · worst {formatMs(state.worstWaitMs)} · drain{" "}
                      {formatDrain(state.drainRelative)} against 1 kHz ·{" "}
                      {formatHours(state.runtimeH, state.runtimeSource === "estimate")} on a
                      charge (the rates and the two run times are Dell's; the line
                      between them is the twin's)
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

      {page === "day" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary day-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <MouseView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  flow={new Set(state?.flowRegions ?? [])}
                  state={state}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="day-desc">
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
              <div className="mini an-hint">
                Highlighted blocks are the parts in use at this step, and
                moving dashes show where the press is going. The bar under
                the mouse is one report interval: the filled half is the
                average wait and the whole bar is the worst. Run times other
                than Dell's two are estimates. Click a block to pin what it
                is.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ClickControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              rates={rates}
              rateHz={state?.rateHz ?? null}
              onRate={chooseRate}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <ClickCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              figures={figures}
              rates={rates}
              motion={motion}
              estimateNote={estimateNote}
              widthNote={widthNote}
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
