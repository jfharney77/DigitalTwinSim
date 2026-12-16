import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { fetchAnatomy, fetchDesk, fetchMonitors, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { DeskView } from "./components/DeskView";
import { DeskControls } from "./components/DeskControls";
import { DeskCounters } from "./components/DeskCounters";
import { SeatView } from "./components/SeatView";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { DeskState, DeskAnatomy, LayoutRow, MonitorId, MonitorInfo } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  tour: "tour",
};

// /?monitor=u3225qe (or /#monitor=u3225qe) opens the 32-inch desk.
function monitorFromUrl(): MonitorId {
  const q = new URLSearchParams(window.location.search).get("monitor");
  const h = window.location.hash.match(/^#monitor=([a-z0-9]+)$/i)?.[1];
  return (q ?? h) === "u3225qe" ? "u3225qe" : "u5226kw";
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

  const [anatomy, setAnatomy] = useState<DeskAnatomy | null>(null);
  const [trace, setTrace] = useState<DeskState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [panelPixels, setPanelPixels] = useState(6144 * 2560);
  const [maxWall, setMaxWall] = useState(430);
  const [layouts, setLayouts] = useState<LayoutRow[]>([]);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const [monitor, setMonitor] = useState<MonitorId>(monitorFromUrl);
  const [monitors, setMonitors] = useState<MonitorInfo[]>([]);
  // The guided tour, the ports catalog and the use cases are about the 52-inch.
  const shownMonitor: MonitorId = page === "day" || page === "anatomy" ? monitor : "u5226kw";
  const tourStart = useRef<string | null>(tourStepFromHash());
  const level = useLevel();

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<DeskState[]>([]);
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
    Promise.all([fetchAnatomy(shownMonitor), fetchDesk(shownMonitor)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setCursor((c) => Math.min(c, po.trace.length - 1));
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setPanelPixels(po.panelPixels);
        setMaxWall(po.maxWallWatts);
        setLayouts(po.layouts);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, shownMonitor]);

  useEffect(() => {
    fetchMonitors()
      .then(setMonitors)
      .catch((e) => setError(String(e)));
  }, []);

  const pickMonitor = useCallback(
    (id: MonitorId) => {
      stop();
      setCursor(0);
      setRegionId(null);
      setMonitor(id);
      const u = new URL(window.location.href);
      if (id === "u5226kw") u.searchParams.delete("monitor");
      else u.searchParams.set("monitor", id);
      if (u.hash.startsWith("#monitor=")) u.hash = "";
      window.history.replaceState(null, "", u.toString());
    },
    [stop],
  );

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
      // Linger on the stage a person actually waits for (the four-way
      // split, while every computer re-detects its display).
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

  // What to print inside a panel region: its owner and the shape it was given.
  const ownerText: Record<string, string> = {};
  for (const s of state?.sources ?? []) {
    if (s.shown) ownerText[s.id] = `${s.label} · ${s.regionWidthPx} × ${s.regionHeightPx}`;
  }

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell UltraSharp {shownMonitor === "u3225qe" ? "32" : "52"} Hub Monitor</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            One desk
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the monitor
          </button>
          <button
            className={page === "components" ? "active" : ""}
            onClick={() => setPage("components")}
          >
            Ports &amp; features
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
            {state
              ? `${state.label} · ${state.sourcesShown} on the panel · ${state.cablesToMonitor} cables`
              : "—"}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage monitor={monitor} />}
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
              // DeskView draws 105 x 69: the map plus margins and labels.
              stageAspect={105 / 69}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the desk page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <DeskView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  owners={state?.regionOwners}
                  ownerText={ownerText}
                  kvmOwner={state?.kvmOwner}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Desk trace: <strong>{state.label}</strong> · docks{" "}
                      {state.docksOnDesk} · extra monitors {state.extraMonitors} ·
                      computers shown {state.sourcesShown} · pixels handed out{" "}
                      {state.pixelsAssigned.toLocaleString("en-US")} · cables{" "}
                      {state.cablesToMonitor} · wall {state.wallWatts} W (draws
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
                <DeskView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  owners={state?.regionOwners}
                  ownerText={ownerText}
                  kvmOwner={state?.kvmOwner}
                />
              )}
              {state && (
                <div className="day-desc">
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
                Highlighted blocks are the parts doing work at this step, and
                a connector is drawn solid once both of its ends are. Each
                computer has a colour; the part of the panel it owns takes
                that colour and shows its resolution, and the computer that
                has the keyboard is tagged. Watch the first laptop arrive on
                one cable and the others on two, and the panel divide
                without ever growing. Click a block to pin what it is.
              </div>
            </div>
            <SeatView
              monitor={monitor}
              layout={state?.layout ?? "none"}
              level={level}
            />
          </div>

          <aside className="controls">
            <DeskControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              monitor={monitor}
              monitors={monitors}
              onMonitor={pickMonitor}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <DeskCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              panelPixels={panelPixels}
              maxWallWatts={maxWall}
              layouts={layouts}
              monitor={monitor}
              monitors={monitors}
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
