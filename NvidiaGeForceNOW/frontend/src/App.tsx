import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchCounterfactual, fetchDataCap, fetchJitter, fetchRateControl, fetchScenarios, fetchStream, fetchTour } from "./api";
import { CompareView, DiffOutline, counterfactualActive, diffRegions } from "@twinsim/twin-ui";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { LoopView } from "./components/LoopView";
import { StreamControls } from "./components/StreamControls";
import { StreamCounters } from "./components/StreamCounters";
import { DataCapPanel } from "./components/DataCapPanel";
import { RateLadderPanel } from "./components/RateLadderPanel";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  Counterfactual,
  DataCapResponse,
  JitterResponse,
  RateControlResponse,
  Scenario,
  StreamState,
  StackAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";
import { RING_MARGIN, localState, ringScale } from "./ringArcs";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "stream" | "anatomy" | "components" | "usecases" | "tour" | "compare";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#compare")) return "compare";
  return "stream";
}

const PAGE_HASH: Record<Page, string> = {
  stream: "",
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

// #step=N / #phase=<name> deep-links start playback at a chosen step, and
// #scenario=<id> picks the trace. They compose with "&" in any order
// (#scenario=path-collapses&phase=starve). All of them fall through
// pageFromHash() and land on the default page. #path=<id> (DCI-140) replays
// the happy path with a jitter buffer sized for that network path.
const HEALTHY = "healthy";
const NO_PATH = "none";

function simHash(): {
  scenario: string;
  path: string;
  step: number | null;
  phase: string | null;
} {
  const out = {
    scenario: HEALTHY,
    path: NO_PATH,
    step: null as number | null,
    phase: null as string | null,
  };
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(scenario|path|step|phase)=([a-z0-9_-]+)$/i);
    if (!m) continue;
    if (m[1] === "scenario") out.scenario = m[2];
    else if (m[1] === "path") out.path = m[2];
    else if (m[1] === "phase") out.phase = m[2];
    else if (/^\d+$/.test(m[2])) out.step = Number(m[2]);
  }
  return out;
}

function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = simHash();
  if (step !== null) return Math.min(step, states.length - 1);
  if (phase !== null) {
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
      : !/^#(anatomy|components|usecases|tour|compare)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<StackAnatomy | null>(null);
  const [trace, setTrace] = useState<StreamState[]>([]);
  // Which trace is playing: the happy path, or the failure scenario. The
  // hash is the source of truth (the picker only rewrites it), so a scenario
  // is always a link.
  const [scenario, setScenario] = useState<string>(() => simHash().scenario);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  // The network path whose jitter the buffer is sized for (DCI-140). Only
  // the happy path takes one; "none" is the trace as it always was.
  const [path, setPath] = useState<string>(() => simHash().path);
  const [jitter, setJitter] = useState<JitterResponse | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(6);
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
  const traceRef = useRef<StreamState[]>([]);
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
    const withPath = scenario === HEALTHY && path !== NO_PATH;
    Promise.all([
      fetchAnatomy(),
      fetchStream(scenario),
      fetchScenarios(),
      withPath ? fetchJitter(path) : Promise.resolve(null),
    ])
      .then(([an, po, sc, ji]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setScenarios(sc);
        setJitter(ji);
        // With a path, the trace and the slack are the jitter route's: the
        // same steps with the path's buffer in the queue and the display.
        setTrace(ji ? ji.trace : po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setArithmetic(ji ? ji.arithmetic : po.arithmetic);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => {
        if (stale) return;
        if (withPath && String(e).includes("jitter 404")) {
          setNotice(`There is no network path called "${path}". Showing the trace with no jitter.`);
          setPath(NO_PATH);
          window.location.hash = "";
          return;
        }
        // A scenario id the backend does not know (a mistyped deep link):
        // say so and show the happy path, not a dead page.
        if (scenario !== HEALTHY && String(e).includes("404")) {
          setNotice(`There is no scenario called "${scenario}". Showing the stream that adapts.`);
          setScenario(HEALTHY);
          window.location.hash = "";
          return;
        }
        setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [level, scenario, path]);

  // The month's data against a cap (TI-073); refetched for the prose level.
  // The reader's slider values live in the panel and survive the refetch.
  const [datacap, setDatacap] = useState<DataCapResponse | null>(null);
  useEffect(() => {
    fetchDataCap()
      .then(setDatacap)
      .catch((e) => setError(String(e)));
  }, [level]);

  // The rate controller on a path that changes (DCI-308); refetched for the
  // prose level. The reader's settings live in the panel.
  const [rateControl, setRateControl] = useState<RateControlResponse | null>(null);
  useEffect(() => {
    fetchRateControl()
      .then(setRateControl)
      .catch((e) => setError(String(e)));
  }, [level]);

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
      // Linger on the long step (the downlink) so its length is visible.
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
      // A scenario change resets the cursor and lets the fetch apply the
      // rest of the hash against the new trace.
      if (next === "stream") {
        const wanted = simHash();
        if (wanted.scenario !== scenario || wanted.path !== path) {
          stop();
          // A path change keeps the cursor: the steps are the same steps.
          if (wanted.scenario !== scenario) {
            setCursor(0);
            setTrace([]);
            hashApplied.current = false;
          }
          setScenario(wanted.scenario);
          setPath(wanted.path);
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
  }, [stop, scenario, path]);

  // The guided tour and the side-by-side view narrate the happy path and
  // drive this same cursor.
  useEffect(() => {
    if ((page === "tour" || page === "compare") && scenario !== HEALTHY) {
      stop();
      setCursor(0);
      setTrace([]);
      setScenario(HEALTHY);
    }
    if ((page === "tour" || page === "compare") && path !== NO_PATH) setPath(NO_PATH);
  }, [page, scenario, path, stop]);

  const pickScenario = useCallback((id: string) => {
    setNotice(null);
    window.location.hash = id === HEALTHY ? "" : `scenario=${id}`;
  }, []);
  const pickPath = useCallback((id: string) => {
    setNotice(null);
    window.location.hash = id === NO_PATH ? "" : `path=${id}`;
  }, []);
  const activeScenario = scenarios.find((s) => s.id === scenario) ?? null;
  const failing = scenario !== HEALTHY;

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  // The click's lap round the map (DCI-136). One lap is the closed round
  // trip, fixed for the whole trace; the local PC's ring uses the same scale.
  const ringScaleUs = ringScale(trace);
  const slackUs = arithmetic?.slackUs;
  const localRing =
    state && arithmetic ? localState(state, arithmetic.localLedgerUs) : null;
  // The local PC renders on the part the stream leaves dashed: each promoted
  // region takes the stage of the region it lights with.
  const localRingRegions = Object.fromEntries(
    Object.entries(cf?.litWith ?? {}).flatMap(([to, from]) => from.map((id) => [id, to])),
  );

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA GeForce NOW</h1>
        <nav className="nav">
          <button
            className={page === "stream" || page === "compare" ? "active" : ""}
            onClick={() => setPage("stream")}
          >
            A stream’s round trip
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Device, network, rig
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Tiers &amp; options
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
        {(page === "stream" || page === "compare") && (
          <span className="sub">
            {state
              ? `${state.label} · round trip ${parseFloat((state.roundTripUs / 1000).toFixed(2))} ms · ${state.framesPastDeadline} frames late${failing ? ` · ${state.framesDropped} dropped` : ""}`
              : "—"}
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
              // LoopView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the stream page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <LoopView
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
                      Stream trace: <strong>{state.label}</strong> · round
                      trip {parseFloat((state.roundTripUs / 1000).toFixed(2))}{" "}
                      ms, of which network{" "}
                      {parseFloat((state.networkUs / 1000).toFixed(2))} ms ·
                      frames past deadline {state.framesPastDeadline} of{" "}
                      {state.framesSent} · on the device{" "}
                      {state.gameDataOnDeviceGb.toFixed(0)} GB and{" "}
                      {state.renderWattsAtDevice.toFixed(0)} W (stage split
                      illustrative)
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

      {(page === "stream" || page === "compare") && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary session-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="session-tour-link compare-toggle"
              aria-pressed={page === "compare"}
              onClick={() => setPage(page === "compare" ? "stream" : "compare")}
            >
              {page === "compare" ? "Back to the single map" : "Compare side by side"}
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {notice && <div className="mini an-error scenario-notice">{notice}</div>}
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
                      <LoopView
                        anatomy={anatomy}
                        active={new Set(state?.activeRegions ?? [])}
                        selected={regionId}
                        onSelect={setRegionId}
                        state={state}
                        ringScaleUs={ringScaleUs}
                        slackUs={slackUs}
                        overlay={
                          <DiffOutline
                            regions={anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={state && ringScaleUs > 0 ? RING_MARGIN : 2.5}
                          />
                        }
                      />
                    ),
                  }}
                  right={{
                    title: cf.title,
                    regions: cf.anatomy.regions,
                    map: (
                      <LoopView
                        anatomy={cf.anatomy}
                        // Nothing dashed lights on the right: a local PC has
                        // no network and no rented rig to do the work.
                        active={
                          new Set(
                            [...counterfactualActive(state?.activeRegions ?? [], cf.litWith)].filter(
                              (id) => cf.anatomy.regions.find((r) => r.id === id)?.kind !== "ghost",
                            ),
                          )
                        }
                        selected={regionId}
                        onSelect={setRegionId}
                        captions={cf.captions}
                        state={localRing}
                        ringScaleUs={ringScaleUs}
                        slackUs={slackUs}
                        ringRegions={localRingRegions}
                        overlay={
                          <DiffOutline
                            regions={cf.anatomy.regions}
                            ids={diffRegions(anatomy.regions, cf.anatomy.regions)}
                            offset={localRing && ringScaleUs > 0 ? RING_MARGIN : 2.5}
                          />
                        }
                      />
                    ),
                  }}
                />
              )}
              {anatomy && page !== "compare" && (
                <LoopView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  state={state}
                  ringScaleUs={ringScaleUs}
                  slackUs={slackUs}
                />
              )}
              {state && (
                <div className="session-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {failing && activeScenario && (
                <div className="mini an-hint scenario-sources">
                  {activeScenario.basis}{" "}
                  {activeScenario.sources.map((src, i) => (
                    <span key={src.url}>
                      {i > 0 ? "; " : "Source: "}
                      <a href={src.url} target="_blank" rel="noreferrer">
                        {src.label}
                      </a>
                    </span>
                  ))}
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
                From the click onward the trace follows one input around
                the loop: out along the bottom, up through the rig, back
                along the top. Watch the round trip counter grow by one
                stage at a time; it is always the exact sum of the seven
                stages listed above it. The ring round the map is the same
                ledger drawn as a lap: one lap is the closed round trip, each
                arc is one stage’s time on the side of the map where it
                happens, and a longer round trip runs on to an outer lap.
                The hatched part of the downlink’s arc is the wait in the
                queue, and the bars in the display count the frames that
                arrived late. The dashed outline on the device is
                where a gaming GPU would be, and it never lights. When the
                path narrows, frames past deadline moves, and it stops once
                the stream sends a smaller picture. Click a block to pin
                what it is.
              </div>
              {rateControl && page !== "compare" && !failing && (
                <RateLadderPanel data={rateControl} />
              )}
            </div>
          </div>

          <aside className="controls">
            <StreamControls
              scenarios={page === "compare" ? [] : scenarios}
              scenario={scenario}
              onScenario={pickScenario}
              path={page === "compare" || failing ? null : path}
              onPath={pickPath}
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
            <StreamCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              arithmetic={arithmetic}
              jitter={jitter}
            />
            {datacap && page !== "compare" && <DataCapPanel data={datacap} />}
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
