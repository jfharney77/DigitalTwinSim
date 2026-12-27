import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchDay, fetchMachines, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ClaimsPage } from "./components/ClaimsPage";
import { BoardView } from "./components/BoardView";
import { DayControls } from "./components/DayControls";
import { DayCounters } from "./components/DayCounters";
import { EstimatePanel } from "./components/EstimatePanel";
import { LevelControl } from "./components/LevelControl";
import { DEEP_SHARES, NightChart, NightPanel } from "./components/Night";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  DayState, LaptopAnatomy, MachineId, MachineInfo, NightSummary,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "day" | "anatomy" | "components" | "usecases" | "claims" | "tour";

// The day page's hash is a list of settings: #machine=xps13,
// #scenario=hot-bag&deep=0, and either with &step=N.
function hashParams(): URLSearchParams {
  return new URLSearchParams(window.location.hash.slice(1));
}

// #machine=xps13 opens the day on the second laptop.
function machineFromHash(): MachineId | null {
  const m = hashParams().get("machine");
  return m === "xps13" || m === "xps14" ? m : null;
}

function hotBagFromHash(): boolean {
  return hashParams().get("scenario") === "hot-bag";
}

function shareFromHash(): number {
  const d = Number(hashParams().get("deep") ?? "50");
  return (DEEP_SHARES as readonly number[]).includes(d) ? d : 50;
}

function dayHash(machine: MachineId, hotBag: boolean, share: number): string {
  const parts = [];
  if (hotBag) parts.push("scenario=hot-bag");
  if (machine !== "xps14") parts.push(`machine=${machine}`);
  if (hotBag && share !== 50) parts.push(`deep=${share}`);
  return `#${parts.join("&")}`;
}

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  if (h.startsWith("#claims")) return "claims";
  return "day";
}

const PAGE_HASH: Record<Page, string> = {
  day: "",
  anatomy: "anatomy",
  components: "components",
  usecases: "usecases",
  claims: "claims",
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
  const params = hashParams();
  const step = params.get("step");
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  const phase = params.get("phase");
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  // A scenario link with no step opens where the night starts.
  if (params.get("scenario")) {
    const i = states.findIndex((s) => s.phase === "standby");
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
      : !/^#(anatomy|components|usecases|claims|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<LaptopAnatomy | null>(null);
  const [machine, setMachine] = useState<MachineId>(machineFromHash() ?? "xps14");
  const [machines, setMachines] = useState<MachineInfo[]>([]);
  const [hotBag, setHotBag] = useState(hotBagFromHash);
  const [deepShare, setDeepShare] = useState(shareFromHash);
  const [night, setNight] = useState<NightSummary | null>(null);
  // The tour plays the ordinary day.
  const inBag = page !== "tour" && hotBag;
  // The tour was written about the XPS 14 and always plays on it.
  const shown: MachineId = page === "tour" ? "xps14" : machine;
  const info = machines.find((m) => m.id === shown) ?? null;
  const absent = new Set(info?.absentRegions ?? []);
  // The XPS 14's drawing, relabelled where the shown machine's parts differ.
  const board =
    anatomy && info && Object.keys(info.regionLabels).length
      ? {
          ...anatomy,
          regions: anatomy.regions.map((r) => ({
            ...r,
            label: info.regionLabels[r.id] ?? r.label,
          })),
        }
      : anatomy;
  const [trace, setTrace] = useState<DayState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [budget, setBudget] = useState({ full: 70, ceiling: 5 });
  const [cursor, setCursor] = useState(0);
  const [viz, setViz] = useState<Viz | null>(null);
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
  const traceRef = useRef<DayState[]>([]);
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
    // A slower answer to an earlier choice must not overwrite a later one.
    let stale = false;
    Promise.all([fetchAnatomy(), fetchDay(shown, inBag, deepShare)])
      .then(([an, po]) => {
        if (stale) return;
        setAnatomy(an);
        setTrace(po.trace);
        setNight(po.night ?? null);
        setCursor((c) => Math.min(c, po.trace.length - 1));
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setBudget({ full: po.batteryWhFull, ceiling: po.lightPackageCeilingWatts });
        if (!hashApplied.current) {
          hashApplied.current = true;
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
  }, [level, shown, inBag, deepShare]);

  useEffect(() => {
    fetchMachines()
      .then(setMachines)
      .catch((e) => setError(String(e)));
  }, []);

  const chooseMachine = (m: MachineId) => {
    stop();
    setMachine(m);
    window.history.replaceState(null, "", dayHash(m, hotBag, deepShare));
  };

  // Turning the bag night on or off jumps to where the two days part.
  const chooseNight = (on: boolean, share: number) => {
    stop();
    setHotBag(on);
    setDeepShare(share);
    const lidClose = trace.findIndex((s) => s.phase === "standby");
    if (lidClose >= 0) setCursor(lidClose);
    window.history.replaceState(null, "", dayHash(machine, on, share));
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

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the expensive stretch (the PL2 burst) so its cost is
      // visible.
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
      const chosen = machineFromHash();
      if (chosen) setMachine(chosen);
      if (pageFromHash() === "day") {
        setHotBag(hotBagFromHash());
        setDeepShare(shareFromHash());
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
        <h1>{shown === "xps13" ? "Dell XPS 13" : "Dell XPS 14"}</h1>
        <nav className="nav">
          <button
            className={page === "day" ? "active" : ""}
            onClick={() => setPage("day")}
          >
            A day on battery
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the laptop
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
            className={page === "claims" ? "active" : ""}
            onClick={() => setPage("claims")}
          >
            Claim ledger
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
            {!state
              ? "—"
              : state.systemWatts > 0
                ? `${state.label} · ${state.hoursRemaining.toFixed(1)} h left at this draw`
                : state.label}
          </span>
        )}
        <LevelControl />
        <ThemeToggle />
      </header>

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}
      {page === "claims" && <ClaimsPage />}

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
              // BoardView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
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
                <BoardView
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
                      Day trace: <strong>{state.label}</strong> · P-cores
                      awake {state.pCoresAwake} / 4 · package{" "}
                      {state.packageWatts} W · {state.batteryWhRemaining.toFixed(2)} Wh
                      left · {state.hoursRemaining.toFixed(1)} h at this draw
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
              {board && (
                <BoardView
                  anatomy={board}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  regionLook={
                    absent.size
                      ? (id) => ({ opacity: absent.has(id) ? 0.18 : 1, dx: 0, dy: 0 })
                      : undefined
                  }
                />
              )}
              {state && (
                <div className="day-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {night && <NightChart night={night} />}
              <TraceViz
                viz={viz}
                trace={trace}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              <EstimatePanel trace={trace} cursor={cursor} />
              <div className="mini an-hint">
                {shown === "xps13"
                  ? "The board drawing is the XPS 14's package. The XPS 13's Core 5 320 is a different chip whose layout this twin has not read, so blocks it does not have are faded. Click a block to pin what it is (the descriptions are the XPS 14's)."
                  : "Highlighted blocks are the parts doing work at this step. Watch P-cores awake: it reads zero through the idle desktop, the video call, the film and the night, because the low-power island (the green block below the ring) carries that work while the big cores and the ring above it are switched off. They wake for the boot and the compile, and the fans wake with them. Click a block to pin what it is."}
              </div>
            </div>
          </div>

          <aside className="controls">
            <DayControls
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
            <NightPanel
              night={night}
              hotBag={hotBag}
              share={deepShare}
              onChoose={chooseNight}
            />
            <DayCounters
              state={state}
              trace={trace}
              stepIndex={cursor}
              stepCount={trace.length}
              batteryWhFull={budget.full}
              ceilingWatts={budget.ceiling}
              machine={machine}
              info={info}
              onMachine={chooseMachine}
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
