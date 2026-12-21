import { useCallback, useEffect, useRef, useState } from "react";
import {
  RESTART_SCENARIO,
  fetchAnatomy,
  fetchScenarios,
  fetchSupport,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PathView } from "./components/PathView";
import { ApprovalTable } from "./components/ApprovalTable";
import { StormPage } from "./components/StormPage";
import { COVERAGE_NAMES, SupportControls } from "./components/SupportControls";
import { SupportCounters } from "./components/SupportCounters";
import { HeldLineReadout, HeldLineTable, useHeldLine } from "./components/HeldLine";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz, TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  ApprovalVariant,
  GatewayMap,
  RestartChoice,
  RestartState,
  ScenarioInfo,
  SupportState,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "support" | "anatomy" | "components" | "usecases" | "tour" | "storm";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#scenario=alert-storm")) return "storm";
  return "support";
}

const PAGE_HASH: Record<Page, string> = {
  support: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
  storm: "scenario=alert-storm",
};

// #approval/<coverage>/<day-HHMM>[/<timeout>]: a request at another time.
function variantFromHash(): ApprovalVariant | null {
  const m = window.location.hash.match(
    /^#approval\/(office|extended|rota)\/([a-z]{3}-\d{4})(?:\/(\d+))?$/,
  );
  return m ? { coverage: m[1], requestAt: m[2], timeout: m[3] ? Number(m[3]) : null } : null;
}

// #scenario=drive-fails-during-gateway-restart[&transport=trap|redfish][&outage=s]
function restartFromHash(): RestartChoice | null {
  const [head, ...rest] = window.location.hash.slice(1).split("&");
  if (head !== `scenario=${RESTART_SCENARIO}`) return null;
  const q = new URLSearchParams(rest.join("&"));
  const outage = Number(q.get("outage") ?? 480);
  return {
    transport: q.get("transport") === "redfish" ? "redfish" : "trap",
    outage: Number.isInteger(outage) && outage >= 1 && outage <= 86400 ? outage : 480,
  };
}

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
  if (h.startsWith("#approval/")) {
    const i = (states as SupportState[]).findIndex((s) => s.approvalWaitMinutes > 0);
    return i >= 0 ? i : null;
  }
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
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|scenario=alert-storm)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<GatewayMap | null>(null);
  const [trace, setTrace] = useState<SupportState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(6);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();
  const [variant, setVariant] = useState<ApprovalVariant | null>(variantFromHash);
  // The tour narrates the usual telling, whatever is picked on the trace page.
  const played = page === "tour" ? null : variant;
  const [restart, setRestart] = useState<RestartChoice | null>(restartFromHash);
  const playedRestart = page === "tour" ? null : restart;
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<SupportState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchSupport(played, playedRestart)])
      .then(([an, po]) => {
        setAnatomy(an);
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
  }, [level, played, playedRestart]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled prose).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  // A lapsed timeout gives a shorter trace, so the cursor may be past it.
  const state = trace[Math.min(cursor, trace.length - 1)] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;
  // Present only while the gateway-restart scenario is the trace on screen.
  const restartState =
    state && "alertsSent" in state ? (state as RestartState) : null;
  const faultNote =
    !restartState && state?.phase === "alert" ? (scenarios[0]?.faultStepNote ?? null) : null;

  // DCI-349: the held-line read-out belongs to the request step of the usual
  // telling and of an approval variant, not to the restart scenario.
  const onRequestStep = page === "support" && state?.phase === "request" && !restartState;
  const heldLine = useHeldLine(onRequestStep);

  const chooseRestart = (r: RestartChoice | null) => {
    stop();
    setCursor(0);
    setRestart(r);
    if (r) setVariant(null);
    window.history.replaceState(
      null,
      "",
      r
        ? `#scenario=${RESTART_SCENARIO}&transport=${r.transport}&outage=${r.outage}`
        : window.location.pathname + window.location.search,
    );
  };

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the expensive step (the wait for approval) so its cost
      // is visible.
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
      if (pageFromHash() === "support") setRestart(restartFromHash());
      if (window.location.hash.startsWith("#approval/")) setVariant(variantFromHash());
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
        <h1>Dell Secure Connect Gateway</h1>
        <nav className="nav">
          <button
            className={page === "support" ? "active" : ""}
            onClick={() => setPage("support")}
          >
            A fault’s life
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Site, firewall, Dell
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
            className={page === "storm" ? "active" : ""}
            onClick={() => setPage("storm")}
          >
            Alert storm
          </button>
        </nav>
        {page === "support" && (
          <span className="sub">
            {state
              ? `${state.label} · ${state.inboundConnectionsFromDell} inbound connections from Dell`
              : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "storm" && <StormPage />}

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
              // PathView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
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
                <PathView
                  anatomy={anatomy}
                  active={stage.lit}
                  activeFlows={new Set(state?.activeFlows ?? [])}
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
                      Support trace: <strong>{state.label}</strong> ·
                      inbound connections from Dell{" "}
                      {state.inboundConnectionsFromDell} · outbound open{" "}
                      {state.outboundConnectionsOpen} · sessions without
                      policy approval {state.sessionsWithoutPolicyApproval} ·
                      approval wait {state.approvalWaitMinutes} min
                      (illustrative)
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

      {page === "support" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary session-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <PathView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  activeFlows={new Set(state?.activeFlows ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  gatewayDown={restartState?.gatewayRestarting ?? false}
                  alertLost={
                    !!restartState &&
                    restartState.alertsLost > 0 &&
                    restartState.activeFlows.includes("alert-in")
                  }
                />
              )}
              {state && (
                <div className="session-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {faultNote && (
                <p className="mini fault-note">
                  {faultNote}{" "}
                  <a
                    href={`#scenario=${RESTART_SCENARIO}&transport=trap&outage=480`}
                    onClick={(e) => {
                      // From the start, not from the fault step's cursor.
                      e.preventDefault();
                      chooseRestart({ transport: "trap", outage: 480 });
                    }}
                  >
                    Play it with the gateway restarting
                  </a>
                </p>
              )}
              <TraceHeroCounters
                specs={viz?.heroCounters}
                trace={trace}
                cursor={cursor}
              />
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              {!restartState && (
                <div className="mini an-hint">
                  Highlighted blocks are the parts doing work at this step, and
                  heavy arrows are the connections in use; each arrow points
                  from the side that opened it. Watch inbound connections from
                  Dell: it reads zero from the first heartbeat to the closed
                  case, including while a Dell engineer is working on the
                  server. The approval step is the cost of the design. Click a
                  block to pin what it is.
                </div>
              )}
            </div>
            {onRequestStep && heldLine.data && (
              <div className="an-card">
                <HeldLineTable choice={heldLine} />
              </div>
            )}
            <div className="an-card">
              <ApprovalTable />
            </div>
          </div>

          <aside className="controls">
            <SupportControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              variant={variant}
              onVariant={(v) => {
                stop();
                setRestart(null);
                setVariant(v);
                window.history.replaceState(
                  null,
                  "",
                  v
                    ? `#approval/${v.coverage}/${v.requestAt}${v.timeout === null ? "" : `/${v.timeout}`}`
                    : window.location.pathname + window.location.search,
                );
              }}
              restart={restart}
              onRestart={chooseRestart}
            />
            <SupportCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              coverageName={variant ? COVERAGE_NAMES[variant.coverage] : null}
            />
            {onRequestStep && <HeldLineReadout choice={heldLine} />}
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
