import { useCallback, useEffect, useRef, useState } from "react";
import { Legend, ThemeToggle, TourPlayer, TraceViz } from "@twinsim/twin-ui";
import type { TourResponse, Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchOptions, fetchTour, fetchTrace } from "./api";
import { AnatomyPage } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { RoomPage } from "./components/RoomPage";
import { ServerView } from "./components/ServerView";
import { BuildControls } from "./components/BuildControls";
import { FindingsCard, VerdictPanel } from "./components/VerdictPanel";
import { LevelControl } from "./components/LevelControl";
import { useLevel } from "./level";
import { buildFromHash, buildHash, sameBuild } from "./buildHash";
import { KIND_LABEL, TWIN } from "./twin";
import type { Build, BuildRequest, Options, ServerAnatomy, TraceState } from "./types";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "trace" | "room" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#room")) return "room";
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "trace";
}

const PAGE_HASH: Record<Page, string> = {
  trace: "",
  room: "room",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

function tourStepFromHash(): string | null {
  const m = window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i);
  return m ? m[1] : null;
}

// #step=N / #phase=<name> start playback at a chosen step.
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
  const [page, setPage] = useState<Page>(pageFromHash);
  useEffect(() => {
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want ? h.startsWith(`#${want}`) : !/^#(room|anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ServerAnatomy | null>(null);
  const [trace, setTrace] = useState<TraceState[]>([]);
  const [options, setOptions] = useState<Options | null>(null);
  // The build picked on the page; null means the default build.
  const [picked, setPicked] = useState<BuildRequest | null>(null);
  const [build, setBuild] = useState<Build | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(null);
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
  const dwell = useRef(0);
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<TraceState[]>([]);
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
      .then((o) => {
        setOptions(o);
        const named = buildFromHash(o);
        if (named) setPicked(named);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const defaults = options?.defaults ?? null;
  const current: BuildRequest | null = picked ?? defaults;
  const isDefault = picked === null || sameBuild(picked, defaults);
  const buildKey = isDefault ? "" : JSON.stringify(picked);
  // Wait for the options when the hash names a build, so the default is not
  // fetched and then replaced.
  const ready = options !== null || !window.location.hash.startsWith("#build=");

  useEffect(() => {
    if (!ready) return;
    Promise.all([fetchAnatomy(), fetchTrace(isDefault ? null : picked)])
      .then(([an, res]) => {
        setError(null);
        setAnatomy(an);
        setBuild(res.build);
        setTrace(res.trace);
        setViz(res.viz ?? null);
        setIntro({ title: res.introTitle, body: res.intro });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(res.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [level, buildKey, ready]);

  const pickBuild = useCallback(
    (b: BuildRequest) => {
      stop();
      setCursor(0);
      setPicked(b);
      window.history.replaceState(null, "", `#${buildHash(b)}`);
    },
    [stop],
  );

  // The tour narrates the default build: opening it puts that build back.
  useEffect(() => {
    if (page === "tour" && !isDefault) setPicked(null);
  }, [page, isDefault]);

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
    timer.current = window.setInterval(tick, Math.max(40, 600 / speedRef.current));
  }, [trace, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, trace.length - 1));
  }, [trace, stop]);

  const reset = useCallback(() => {
    stop();
    setCursor(0);
  }, [stop]);

  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const named = buildFromHash(options);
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
  }, [stop, options]);

  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const selectedRegion = anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>{TWIN.title}</h1>
        <nav className="nav">
          <button className={page === "trace" ? "active" : ""} onClick={() => setPage("trace")}>
            {TWIN.tracePage}
          </button>
          <button className={page === "room" ? "active" : ""} onClick={() => setPage("room")}>
            Your room
          </button>
          <button className={page === "anatomy" ? "active" : ""} onClick={() => setPage("anatomy")}>
            Inside the server
          </button>
          <button className={page === "components" ? "active" : ""} onClick={() => setPage("components")}>
            Components &amp; options
          </button>
          <button className={page === "usecases" ? "active" : ""} onClick={() => setPage("usecases")}>
            Use cases
          </button>
          <button className={page === "tour" ? "active" : ""} onClick={() => setPage("tour")}>
            Guided tour
          </button>
        </nav>
        {page === "trace" && <span className="sub">{state ? state.label : "—"}</span>}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "room" && <RoomPage level={level} />}
      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}

      {page === "tour" && (
        <div className="tour-page">
          {(tourError || error) && <div className="mini an-error">{tourError ?? error}</div>}
          {tour && anatomy && (
            <TourPlayer
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              stageAspect={TWIN.stageAspect}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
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
                  {state && (
                    <p className="tour-trace">
                      Trace: <strong>{state.label}</strong>
                      {state.counters.length > 0 &&
                        ` · ${state.counters
                          .slice(0, 3)
                          .map((c) => `${c.label} ${c.value}`)
                          .join(" · ")}`}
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

      {page === "trace" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button className="primary poweron-tour-link" onClick={() => setPage("tour")}>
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
                  absent={new Set((state?.absentRegions as string[] | undefined) ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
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
              <div className="mini an-hint">{TWIN.hint}</div>
            </div>
            {build && <FindingsCard build={build} />}
          </div>

          <aside className="controls">
            {current && (
              <BuildControls
                options={options}
                build={current}
                onBuild={pickBuild}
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
            <VerdictPanel build={build} state={state} stepIndex={cursor} stepCount={trace.length} />
            {selectedRegion && (
              <section className="an-panel">
                <h2>{selectedRegion.label}</h2>
                <p className="an-desc">{selectedRegion.description}</p>
              </section>
            )}
            {anatomy && (
              <section className="an-panel">
                <Legend
                  regions={anatomy.regions}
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
