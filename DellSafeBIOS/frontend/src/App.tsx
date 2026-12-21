import { useCallback, useEffect, useRef, useState } from "react";
import {
  BASELINE,
  fetchAnatomy,
  fetchScenarios,
  fetchTour,
  fetchVerify,
  fetchEvidence,
} from "./api";
import { BlindWindowPanel } from "./components/BlindWindowPanel";
import { ChallengePanel } from "./components/ChallengePanel";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { TrustView } from "./components/TrustView";
import { VerifyControls } from "./components/VerifyControls";
import { VerifyCounters } from "./components/VerifyCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle, TraceHeroCounters, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { EvidenceResponse, ScenarioInfo, VerifyState, TrustMap } from "./types";
import { caption } from "./digestGlyphs";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

// Illustrative elapsed time: minutes under an hour, hours above.
function fmt(minutes: number): string {
  return minutes < 60 ? `${minutes} min` : `${(minutes / 60).toFixed(1)} h`;
}

type Page = "verify" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "verify";
}

const PAGE_HASH: Record<Page, string> = {
  verify: "",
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

// The verification page's hash is key=value pairs: #step=N, #phase=<name>,
// #scenario=<id>, or combinations (#scenario=offline-laptop&phase=offline).
function hashParams(): URLSearchParams {
  const h = window.location.hash.replace(/^#/, "");
  return /^(step|phase|scenario)=/.test(h)
    ? new URLSearchParams(h)
    : new URLSearchParams();
}

function scenarioFromHash(): string {
  return hashParams().get("scenario") ?? BASELINE;
}

// #step=N / #phase=<name> deep-links start playback at a chosen step; both
// fall through pageFromHash() and land on the default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const p = hashParams();
  const step = p.get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = p.get("phase");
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

  const [anatomy, setAnatomy] = useState<TrustMap | null>(null);
  const [trace, setTrace] = useState<VerifyState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  // Regions the TI-089 panel asks the map to mark.
  const [reach, setReach] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  // The tour narrates the default trace, so it always plays that one.
  const activeScenario = page === "tour" ? BASELINE : scenario;
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<VerifyState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchVerify(activeScenario), fetchScenarios()])
      .then(([an, po, sc]) => {
        setAnatomy(an);
        setScenarios(sc);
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
  }, [level, activeScenario]);

  // The bytes and digests the map draws (DCI-336): one row per trace step,
  // no prose, so the reading level does not refetch it.
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null);
  useEffect(() => {
    let live = true;
    setEvidence(null);
    fetchEvidence(activeScenario)
      .then((ev) => live && setEvidence(ev))
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [activeScenario]);

  const chooseScenario = useCallback((id: string) => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
    setScenario(id);
    // Both stories share their first seven steps; open on the blind stage.
    hashApplied.current = true;
    setCursor(id === BASELINE ? 0 : 6);
    window.history.replaceState(null, "", id === BASELINE ? "#" : `#scenario=${id}`);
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
  // Only when the row is this step's: a scenario switch refetches both.
  const stepEvidence =
    evidence && state && evidence.steps[cursor]?.phase === state.phase
      ? evidence.steps[cursor]
      : null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the long stage (the wait for the next scheduled check)
      // so its real-world cost is visible.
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
      if (pageFromHash() === "verify") setScenario(scenarioFromHash());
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
        <h1>Dell SafeBIOS</h1>
        <nav className="nav">
          <button
            className={page === "verify" ? "active" : ""}
            onClick={() => setPage("verify")}
          >
            Verification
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
            Capabilities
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
        {page === "verify" && (
          <span className="sub">
            {state ? `${state.label} · t+${fmt(state.elapsedMinutes)}` : "—"}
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
              // TrustView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the verification page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <TrustView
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
                      Verification trace: <strong>{state.label}</strong> · t+
                      {fmt(state.elapsedMinutes)} (illustrative) · bytes
                      altered {state.tamperedBytes} · own report{" "}
                      {state.localSelfReport} · off-host verdict{" "}
                      {state.offHostVerdict} · verdicts decided on the host{" "}
                      {state.verdictsDecidedOnHost}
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

      {page === "verify" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary verify-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <TrustView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  reach={reach}
                  evidence={stepEvidence}
                />
              )}
              {stepEvidence && evidence && (
                <p className="mini digest-caption">
                  <span className="digest-count">{caption(stepEvidence)}</span>.{" "}
                  Ticks are the image&apos;s bytes, block by block; the two
                  grids are the measured digest (in the agent) and the
                  reference (in Dell&apos;s store), one cell per hex
                  character, shaded by its value, outlined where they differ.{" "}
                  {evidence.note}
                </p>
              )}
              {state && (
                <div className="verify-desc">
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
                Highlighted blocks are the parts taking part at this step.
                The outlined box is the device; the dashed line across it
                separates Windows from the firmware beneath. The strip in
                the middle is the device&apos;s edge, and everything right of
                it is off the host. Watch which side is lit when a verdict
                is reached. The attack and all timings are illustrative; the
                24-hour interval, the capture on failure and the result
                locations are Dell&apos;s. Click a block to pin what it is;
                the full tour lives under Guided tour.
              </div>
              <ChallengePanel onReach={setReach} />
            </div>
          </div>

          <aside className="controls">
            {scenarios.length > 1 && (
              <section className="an-panel scenario-picker">
                <h2>Scenario</h2>
                <div className="btnrow">
                  {scenarios.map((sc) => (
                    <button
                      key={sc.id}
                      className={sc.id === scenario ? "active primary" : ""}
                      aria-pressed={sc.id === scenario}
                      onClick={() => chooseScenario(sc.id)}
                    >
                      {sc.name}
                    </button>
                  ))}
                </div>
                <p className="mini">
                  {scenarios.find((sc) => sc.id === scenario)?.summary ?? ""}
                </p>
              </section>
            )}
            <VerifyControls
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
            <VerifyCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            <BlindWindowPanel
              traceUndetectedH={
                trace.length
                  ? trace[trace.length - 1].undetectedTamperMinutes / 60
                  : null
              }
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
