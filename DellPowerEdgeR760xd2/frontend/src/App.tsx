import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchAirflow, fetchOptions, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ServerView } from "./components/ServerView";
import { BuildControls } from "./components/BuildControls";
import { AirflowCounters, RulesPanel } from "./components/AirflowCounters";
import { buildFromHash, buildHash, failFromHash, sameBuild } from "./buildHash";
import { FanFailurePanel } from "./components/FanFailurePanel";
import type { AirMark } from "./components/ServerView";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { AirflowState, BuildRequest, BuildSummary, Options, ServerAnatomy } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "airflow" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "airflow";
}

const PAGE_HASH: Record<Page, string> = {
  airflow: "",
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
  const [trace, setTrace] = useState<AirflowState[]>([]);
  const [options, setOptions] = useState<Options | null>(null);
  // The build picked on the page; null until options arrive or a hash names one.
  const [picked, setPicked] = useState<BuildRequest | null>(() => buildFromHash(window.location.hash));
  const [order, setOrder] = useState<BuildSummary | null>(null);
  // "Fail one fan": asks the backend for the trace with a fan stopped.
  const [failFan, setFailFan] = useState(() => failFromHash(window.location.hash));
  // The step to jump to once the trace the toggle (or a #fail=1 link) asked for arrives.
  const jumpTo = useRef<string | null>(
    window.location.hash === "#fail=1" ? "fans-resettle" : null,
  );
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
  const traceRef = useRef<AirflowState[]>([]);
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

  const defaultOrder: BuildRequest | null = options ? options.default : null;
  const current: BuildRequest | null = picked ?? defaultOrder;
  // The default build is a GET (snapshotted on the hosted build); any other
  // is a POST. The key keeps the effect from refetching on identity changes.
  const isDefault = picked === null || sameBuild(picked, defaultOrder);
  const orderKey = isDefault ? "" : buildHash(picked!);

  // The trace is pure data from the backend engine; fetch it per order and
  // play it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchAirflow(isDefault ? null : picked, failFan)])
      .then(([an, po]) => {
        setError(null);
        setAnatomy(an);
        setOrder(po.build);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        const jump = jumpTo.current;
        jumpTo.current = null;
        if (jump) {
          const i = po.trace.findIndex((s) => s.phase === jump);
          if (i >= 0) setCursor(i);
        }
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, orderKey, failFan]);

  const pickOrder = useCallback(
    (o: BuildRequest) => {
      stop();
      setCursor(0);
      setPicked(o);
      window.history.replaceState(null, "", `#${buildHash(o)}${failFan ? "&fail=1" : ""}`);
    },
    [stop, failFan],
  );

  const toggleFail = useCallback(
    (on: boolean) => {
      stop();
      jumpTo.current = on ? "fan-fails" : "fans-settle";
      setFailFan(on);
      const hash = picked
        ? `#${buildHash(picked)}${on ? "&fail=1" : ""}`
        : on ? "#fail=1" : window.location.pathname + window.location.search;
      window.history.replaceState(null, "", hash);
    },
    [stop, picked],
  );

  // The tour narrates the default order with every fan turning: opening it
  // puts that order back.
  useEffect(() => {
    if (page === "tour" && !isDefault) setPicked(null);
    if (page === "tour" && failFan) setFailFan(false);
  }, [page, isDefault, failFan]);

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
      const named = buildFromHash(window.location.hash);
      if (window.location.hash === "#fail=1") {
        stop();
        jumpTo.current = "fans-resettle";
        setPicked(null);
        setFailFan(true);
      }
      if (named) {
        stop();
        setCursor(0);
        setPicked(named);
        setFailFan(failFromHash(window.location.hash));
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

  // What the map draws at this step: the air temperature at each stage
  // boundary the air has reached, and the rear module faint when unfitted.
  const air: AirMark[] | undefined =
    state && !order?.refused && state.step >= 2
      ? [
          { x: 0.5, label: "room", c: state.inletC },
          { x: 16.5, label: "front row", c: state.frontAirC },
          { x: 33.5, label: "middle row", c: state.middleAirC },
          { x: 43, label: "at the CPUs", c: state.cpuInletC },
          { x: 67.5, label: "after the CPUs", c: state.rearAirC },
          { x: 99.5, label: "exhaust", c: state.exhaustC },
        ]
      : undefined;
  const mapPaths = {
    air,
    absent: new Set(order && !order.rearFitted ? ["drives-rear"] : []),
  };

  // With a fan stopped: which fan to grey, and which parts are over their
  // limit at this step's temperatures.
  const failure = order?.fanFailure;
  const failing =
    failure && state && ["fan-fails", "fans-resettle", "exhaust"].includes(state.phase)
      ? failure
      : null;
  const fanMarks = failing
    ? {
        fansOut: 6 - failing.fansAlive,
        over: failing.margins.flatMap((m) => {
          const temp = {
            cpu: state!.cpuCaseC,
            "front-disk": state!.frontDiskC,
            "middle-disk": state!.middleDiskC,
            "rear-disk": state!.rearDiskC,
          }[m.part];
          if (temp === null || temp <= m.limitC) return [];
          const ids = {
            cpu: ["cpu1", "cpu2"],
            "front-disk": ["drives-front"],
            "middle-disk": ["drives-mid"],
            "rear-disk": ["drives-rear"],
          }[m.part];
          return ids.map((id) => ({ id, by: Number((temp - m.limitC).toFixed(1)) }));
        }),
      }
    : undefined;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerEdge R760xd2</h1>
        <nav className="nav">
          <button
            className={page === "airflow" ? "active" : ""}
            onClick={() => setPage("airflow")}
          >
            Drives and airflow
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
        {page === "airflow" && (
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
              // ServerView draws 105 x 51: the map plus margins and the air strip.
              stageAspect={105 / 51}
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
                      Trace: <strong>{state.label}</strong> · fans {state.fanDutyPct} % · heat{" "}
                      {state.systemWatts} W (airflow constants are estimates)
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

      {page === "airflow" && (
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
                  fanMarks={fanMarks}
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
                Highlighted blocks are the parts the step is about. The dashed
                arrow is the air, front (left) to rear (right); under the map is
                its temperature at each stage it has reached. A faint dotted
                block is a part this build does not fit. Click a block to pin
                what it is; the full tour lives under Guided tour.
              </div>
            </div>
            {failure && <FanFailurePanel failure={failure} />}
            {order && <RulesPanel build={order} />}
          </div>

          <aside className="controls">
            {current && (
              <BuildControls
                options={options}
                build={current}
                onBuild={pickOrder}
                failFan={failFan}
                canFail={!order?.refused}
                onFailFan={toggleFail}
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
            <AirflowCounters
              build={order}
              state={state}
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
