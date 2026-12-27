import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { RefObject } from "react";
import { fetchAnatomy, fetchPowerOn, fetchScenarios, fetchSps, fetchTour } from "./api";
import { AnatomyPage } from "./components/AnatomyPage";
import { BatteryPanel } from "./components/BatteryPanel";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { ChassisView } from "./components/ChassisView";
import type { Gauge } from "./components/ChassisView";
import { PairLegend, PairOverlay } from "./components/PairOverlay";
import { describePair } from "./pairMarks";
import { PowerOnControls } from "./components/PowerOnControls";
import { PowerOnCounters } from "./components/PowerOnCounters";
import { LevelControl } from "./components/LevelControl";
import { TourPlayer, TwinLayout, useReducedMotion } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import type {
  ChassisAnatomy,
  PowerOnState,
  RegionKind,
  ScenarioInfo,
  SpsStudy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)
// ChassisView draws the 100 x 52 map inside a 2.5-unit outline margin plus
// 4 units of orientation labels: 105 x 61. The tour stage keeps that ratio so
// the page does not change height while the camera tweens.
const STAGE_ASPECT = 105 / 61;

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

// The header tabs, as data — TwinLayout renders them.
const TABS = [
  { id: "poweron", label: "Power-on" },
  { id: "anatomy", label: "Inside the engine" },
  { id: "components", label: "Components & options" },
  { id: "usecases", label: "Use cases" },
  { id: "tour", label: "Guided tour" },
] as const satisfies readonly { id: Page; label: string }[];

const PAGE_HASH: Record<Page, string> = {
  poweron: "",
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

// The battery-aging scenario: /#scenario=battery-aging[&age=5&temp=35][&step=N].
// Ages and temperatures are limited to the values a static build snapshots
// (frontend/static.json).
const BATTERY_SCENARIO = "battery-aging";
const BATTERY_AGES = [0, 1, 2, 3, 5, 7];
const BATTERY_TEMPS = [25, 35];

function batteryFromHash(): { on: boolean; ageYears: number; cabinetC: number } {
  const h = window.location.hash;
  const pick = (name: string, allowed: number[]) => {
    const m = h.match(new RegExp(`[#&]${name}=(\\d+)`));
    return m && allowed.includes(Number(m[1])) ? Number(m[1]) : allowed[0];
  };
  return {
    on: /[#&]scenario=battery-aging(&|$)/.test(h),
    ageYears: pick("age", BATTERY_AGES),
    cabinetC: pick("temp", BATTERY_TEMPS),
  };
}

function batteryHash(ageYears: number, cabinetC: number): string {
  return `scenario=${BATTERY_SCENARIO}&age=${ageYears}&temp=${cabinetC}`;
}

// Deep-link into the trace: /#step=N or /#phase=<name>. Returns the starting
// cursor, or null when the hash matches neither pattern (or names an unknown
// phase) — in which case playback starts at 0 as before.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const h = window.location.hash;
  const step = h.match(/[#&]step=(\d+)$/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = h.match(/[#&]phase=([a-z0-9_-]+)$/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
    return i >= 0 ? i : null;
  }
  return null;
}

// The step the battery scenario changes. The default trace carries no battery
// figures, so it is found by the region only that step lights alone.
function spsStepOf(states: PowerOnState[]): number {
  const i = states.findIndex(
    (s) => s.activeRegions.length > 0 && s.activeRegions.every((id) => id.startsWith("sps-")),
  );
  return Math.max(0, i);
}

// Whether the guided tour is playing. The shared player does not hand its
// play state to the stage, so this reads the transport button it renders
// (it says "Pause" only while playing). If that markup ever changes this
// reads false, and the fans simply stand still in the tour.
function useTourPlaying(root: RefObject<HTMLElement>, enabled: boolean): boolean {
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    const el = root.current;
    if (!enabled || !el) {
      setPlaying(false);
      return;
    }
    const read = () =>
      setPlaying(
        el.querySelector(".tour-buttons button.primary")?.textContent?.trim() === "Pause",
      );
    read();
    const observer = new MutationObserver(read);
    observer.observe(el, { subtree: true, childList: true, characterData: true });
    return () => observer.disconnect();
  }, [root, enabled]);
  return playing;
}

// Keep in sync with KIND_STYLE in ChassisView.tsx.

const KIND_LABEL: Record<RegionKind, string> = {
  storage: "NVMe drive enclosure (DME)",
  vault: "vault-to-flash",
  cache: "cache (DRAM)",
  cpu: "director CPU",
  fabric: "InfiniBand fabric",
  io: "front-end I/O modules",
  power: "power supply",
  cooling: "fan pack",
  battery: "standby power supply",
  management: "management ports",
  board: "director board",
};

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [battery, setBattery] = useState(batteryFromHash);
  const batteryRef = useRef(battery);
  batteryRef.current = battery;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages may append their
    // own deep-link segments (e.g. #anatomy/<regionId>).
    // The trace page owns every other hash (#step=, #phase=), so it only
    // rewrites the hash when it still names another page.
    const want = PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    // Coming back to the power-on page keeps a chosen battery scenario.
    const { on, ageYears, cabinetC } = batteryRef.current;
    if (!onPage) {
      window.location.hash =
        page === "poweron" && on ? batteryHash(ageYears, cabinetC) : want;
    }
    document.body.classList.add("dell-body");
  }, [page]);

  // Follow hash changes made outside the tabs (the use-case page's "Go
  // deeper" buttons, the browser's back/forward) so the URL and page agree.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      // Another page's hash says nothing about the battery, so leave it.
      if (pageFromHash() === "poweron") setBattery(batteryFromHash());
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const [anatomy, setAnatomy] = useState<ChassisAnatomy | null>(null);
  const [trace, setTrace] = useState<PowerOnState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();
  const [tour, setTour] = useState<TourResponse | null>(null);
  const [tourError, setTourError] = useState<string | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());

  const timer = useRef<number | null>(null);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
  // Apply a #step=/#phase= deep link only on the first successful trace load,
  // so a reading-level refetch does not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;

  const stop = useCallback(() => {
    if (timer.current !== null) {
      clearInterval(timer.current);
      timer.current = null;
    }
    setRunning(false);
  }, []);

  // The trace is pure data from the backend engine; fetch it once and play
  // it back here — the clock lives in the frontend, never in the engine. The
  // tour always narrates the plain power-on.
  const batteryLive = battery.on && page !== "tour";
  useEffect(() => {
    // Only the newest request may land: the age buttons can be clicked faster
    // than the backend answers.
    let stale = false;
    const want = batteryLive
      ? { ageYears: battery.ageYears, cabinetC: battery.cabinetC }
      : undefined;
    Promise.all([fetchAnatomy(), fetchPowerOn(want)])
      .then(([an, po]) => {
        if (stale) return;
        setError(null);
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = initialStepFromHash(po.trace);
          if (start !== null) setCursor(start);
          else if (want) setCursor(spsStepOf(po.trace));
        }
      })
      .catch((e) => !stale && setError(String(e)));
    return () => {
      stale = true;
    };
  }, [level, batteryLive, battery.ageYears, battery.cabinetC]);

  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [study, setStudy] = useState<SpsStudy | null>(null);
  const [studyError, setStudyError] = useState<string | null>(null);
  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; power-on still plays
  }, [level]);
  useEffect(() => {
    if (!battery.on) return;
    fetchSps()
      .then(setStudy)
      .catch((e) => setStudyError(String(e)));
  }, [level, battery.on]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled server-side).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = trace[cursor] ?? null;
  const done = cursor >= trace.length - 1 && trace.length > 0;

  // Live gauges for the floorplan, every number from the trace. Fan packs
  // turn at the step's fanPercent. Each PSU fills to the step's powerWatts
  // as a share of the largest powerWatts in this run: the trace carries no
  // PSU rating, so the view does not invent one.
  const reducedMotion = useReducedMotion();
  const peakWatts = useMemo(
    () => trace.reduce((peak, s) => Math.max(peak, s.powerWatts), 0),
    [trace],
  );
  const gauges = useMemo(() => {
    if (!anatomy || !state) return undefined;
    const out: Record<string, Gauge> = {};
    for (const r of anatomy.regions) {
      if (r.kind === "cooling") {
        out[r.id] = { kind: "spin", percent: state.fanPercent };
      } else if (r.kind === "power") {
        out[r.id] = {
          kind: "fill",
          fraction: peakWatts > 0 ? state.powerWatts / peakWatts : 0,
          label: "share of this run's peak",
        };
      }
    }
    return out;
  }, [anatomy, state, peakWatts]);
  const activeRegions = useMemo(() => new Set(state?.activeRegions ?? []), [state]);
  // Regions this step lights that the step before it did not. The first step
  // has nothing before it, so whatever it lights counts as newly active (the
  // default trace lights nothing there).
  const woke = useMemo(() => {
    const before = new Set(cursor > 0 ? trace[cursor - 1]?.activeRegions ?? [] : []);
    return new Set((state?.activeRegions ?? []).filter((id) => !before.has(id)));
  }, [trace, cursor, state]);
  // While the trace plays, a step is held for its (capped) cycle cost in
  // ticks; the wake ring fades over that. Stepping by hand has no dwell.
  const wakeFadeMs =
    running && !reducedMotion && state
      ? Math.max(1, Math.min(state.cycleCost, MAX_DWELL)) * Math.max(40, 600 / speed)
      : undefined;
  const tourPage = useRef<HTMLDivElement>(null);
  const tourPlaying = useTourPlaying(tourPage, page === "tour" && tour !== null && anatomy !== null);

  const run = useCallback(() => {
    if (timer.current !== null || trace.length === 0) return;
    // restart if finished
    setCursor((c) => (c >= trace.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on long stages (PowerMaxOS boot, pool assembly) so their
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

  // Retune the interval live when speed changes mid-run.
  useEffect(() => {
    if (timer.current === null) return;
    stop();
    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [speed]);

  const chooseScenario = useCallback(
    (id: string) => {
      stop();
      const on = id === BATTERY_SCENARIO;
      const next = { ...batteryRef.current, on };
      setBattery(next);
      window.history.replaceState(
        null,
        "",
        on ? `#${batteryHash(next.ageYears, next.cabinetC)}` : window.location.pathname,
      );
      // The self-test is the step this scenario changes, so go to it.
      if (on) setCursor(spsStepOf(trace));
    },
    [stop, trace],
  );
  const chooseBattery = useCallback((ageYears: number, cabinetC: number) => {
    setBattery({ on: true, ageYears, cabinetC });
    window.history.replaceState(null, "", `#${batteryHash(ageYears, cabinetC)}`);
  }, []);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <TwinLayout
      title="PowerMax"
      tabs={TABS}
      active={page}
      onTab={setPage}
      subtitle={
        page === "poweron" && state
          ? `${state.label} · t+${state.elapsedSeconds}s`
          : undefined
      }
      aside={<LevelControl />}
    >

      {page === "anatomy" && <AnatomyPage />}
      {page === "components" && <CatalogPage />}
      {page === "usecases" && <UseCasePage />}

      {page === "tour" && (
        <div className="tour-page" ref={tourPage}>
          {(tourError || error) && (
            <div className="mini an-error">{tourError ?? error}</div>
          )}
          {tour && anatomy && (
            <TourPlayer
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              stageAspect={STAGE_ASPECT}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the power-on page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <ChassisView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  gauges={gauges}
                  gaugesStill={stage.reducedMotion || !tourPlaying}
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Power-on trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative)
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

      {page === "poweron" && (
        <>
          <div className="an-hero">
            <h2>What happens when you plug it in</h2>
            <p>
              A storage array has no power button — it starts booting the
              moment AC arrives. Both directors of a node pair come up side by
              side, validate the vault that protects their write cache, bring
              up the InfiniBand fabric, discover the NVMe drives in the
              enclosure they both reach, and assemble the pool before a single
              volume goes online. Play the trace and watch each stage light up
              the hardware it runs on.
            </p>
            {scenarios.length > 1 && (
              <div className="uc-tabs sps-scenarios">
                {scenarios.map((sc) => (
                  <button
                    key={sc.id}
                    className={(sc.id === BATTERY_SCENARIO) === battery.on ? "active" : ""}
                    title={sc.summary}
                    onClick={() => chooseScenario(sc.id)}
                  >
                    {sc.name}
                  </button>
                ))}
              </div>
            )}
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
                <ChassisView
                  anatomy={anatomy}
                  active={activeRegions}
                  selected={regionId}
                  onSelect={setRegionId}
                  gauges={gauges}
                  woke={woke}
                  gaugesStill={reducedMotion}
                  wakeFadeMs={wakeFadeMs}
                  overlay={<PairOverlay regions={anatomy.regions} trace={trace} cursor={cursor} />}
                  overlayDescription={describePair(trace, cursor, anatomy.regions)}
                />
              )}
              {anatomy && trace.length > 0 && (
                <PairLegend regions={anatomy.regions} trace={trace} />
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
                Highlighted blocks are the parts doing work at this step.
                Click a block to pin what it is; the full tour lives under
                Inside the engine. A ring marks a block that started work on
                this step. The fan glyphs turn at the trace's fan speed, and
                each power supply fills to the step's power draw as a share of
                this run's peak (the trace carries no power supply rating).
              </div>
            </div>
            {battery.on && studyError && (
              <div className="mini an-error">{studyError}</div>
            )}
            {battery.on && study && (
              <BatteryPanel
                study={study}
                ages={BATTERY_AGES}
                temps={BATTERY_TEMPS}
                ageYears={battery.ageYears}
                cabinetC={battery.cabinetC}
                onChoose={chooseBattery}
              />
            )}
          </div>

          <aside className="controls">
            <PowerOnControls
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
            <PowerOnCounters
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
    </TwinLayout>
  );
}
