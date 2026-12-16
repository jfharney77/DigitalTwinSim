import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchScenarios, fetchShift, fetchTour, postShift } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { PowerMapView } from "./components/PowerMapView";
import { ShiftControls } from "./components/ShiftControls";
import { ShiftCounters } from "./components/ShiftCounters";
import { LabPanel } from "./components/LabPanel";
import { LabControls } from "./components/LabControls";
import { fetchExplain, fetchLabs, labFromHash } from "./labs";
import type { Lab } from "./labs";
import type { AntiFlicker, Explain, Scenario } from "./types";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { LaptopAnatomy, ScenarioInfo, ShiftState } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "shift" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "shift";
}

const PAGE_HASH: Record<Page, string> = {
  shift: "",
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

// #scenario=<id> picks the call at load.
function scenarioFromHash(): string {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)$/i);
  return m ? m[1] : "sunset-2160p60";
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

  const [anatomy, setAnatomy] = useState<LaptopAnatomy | null>(null);
  const [trace, setTrace] = useState<ShiftState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  // Graded lab (#labs, #lab=<id>): the reader edits a Scenario and the
  // backend grades the trace it produces. The trace above stays the served one.
  const [labs, setLabs] = useState<Lab[]>([]);
  const [explains, setExplains] = useState<Explain[]>([]);
  const [labsOpen, setLabsOpen] = useState(() => labFromHash().open);
  const [activeLabId, setActiveLabId] = useState<string | null>(() => labFromHash().id);
  const [labScenario, setLabScenario] = useState<Scenario | null>(null);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  // The reader's anti-flicker pick for the shown call; null is the
  // scenario's own. `servedFlicker` is what the loaded trace was run with.
  const [flickerPick, setFlickerPick] = useState<AntiFlicker | null>(null);
  const [servedFlicker, setServedFlicker] = useState<AntiFlicker>("off");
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
  const traceRef = useRef<ShiftState[]>([]);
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
    // The guided tour is pinned to the served call, so a pick is not applied there.
    const pick = page === "tour" ? null : flickerPick;
    const call = fetchShift(scenario).then((served) =>
      pick === null || pick === (served.inputs.antiFlicker ?? "off")
        ? served
        : postShift({ ...served.inputs, antiFlicker: pick }),
    );
    Promise.all([fetchAnatomy(), call])
      .then(([an, po]) => {
        setServedFlicker(po.inputs.antiFlicker ?? "off");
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
  }, [level, scenario, flickerPick, page === "tour"]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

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
      // Linger on the stretch in direct sun, where the shell's budget binds.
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

  useEffect(() => {
    Promise.all([fetchLabs(), fetchExplain()])
      .then(([ls, ex]) => {
        setLabs(ls);
        setExplains(ex);
      })
      .catch(() => setLabs([]));
  }, [level]);
  const activeLab = labs.find((l) => l.id === activeLabId) ?? labs[0] ?? null;
  useEffect(() => {
    if (activeLab && labScenario === null) setLabScenario(activeLab.start);
  }, [activeLab, labScenario]);
  useEffect(() => {
    const onHash = () => {
      const h = labFromHash();
      setLabsOpen(h.open);
      if (h.id) setActiveLabId(h.id);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Live readings drawn on the map at the cursor.
  const badges: Record<string, string> | undefined = state
    ? {
        room: `${state.roomLux.toFixed(0)} lux`,
        lamp: state.lamp ? "on · +200 lux" : "off",
        sensor: `${state.electrons.toFixed(0)} e- · SNR ${state.snr.toFixed(1)}`,
        isp: `${state.exposureMs.toFixed(1)} ms · +${state.gainDb.toFixed(1)} dB`,
      }
    : undefined;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell Pro 7 Webcam</h1>
        <nav className="nav">
          <button
            className={page === "shift" ? "active" : ""}
            onClick={() => setPage("shift")}
          >
            A call through a sunset
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the camera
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
        {page === "shift" && (
          <span className="sub">
            {state
              ? `${state.label} · ${state.mode} · SNR ${state.snr.toFixed(1)}`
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
              // PowerMapView draws 105 x 73: the map plus margins and labels.
              stageAspect={105 / 73}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the shift page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <PowerMapView
                  anatomy={anatomy}
                  active={stage.lit}
                  badges={badges}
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
                      Call trace: <strong>{state.label}</strong> · minute {state.minute} ·{" "}
                      {state.sceneLux.toFixed(0)} lux · {state.mode} · exposure{" "}
                      {state.exposureMs.toFixed(1)} of {state.exposureLimitMs.toFixed(1)} ms ·{" "}
                      {state.electrons.toFixed(0)} electrons · SNR {state.snr.toFixed(1)}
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

      {page === "shift" && (
        <>
          <div className="an-hero">
            <h2>{intro?.title ?? ""}</h2>
            <p>{intro?.body ?? ""}</p>
            <button
              className="primary shift-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>{" "}
            <button
              className="shift-lab-link"
              onClick={() => {
                window.location.hash = "#labs";
              }}
            >
              Graded lab
            </button>
          </div>
          {labsOpen && (
            <LabPanel
              labs={labs}
              lab={activeLab}
              scenario={labScenario}
              explains={explains}
              idleNote="A call that ends early skips the dark minutes and passes nothing."
              controls={labScenario && <LabControls scenario={labScenario} onChange={setLabScenario} />}
              onSelect={(l) => {
                setActiveLabId(l.id);
                setLabScenario(l.start);
                window.history.replaceState(null, "", `#lab=${l.id}`);
              }}
              onLoadStart={(l) => setLabScenario(l.start)}
              onClose={() => {
                window.location.hash = "";
              }}
            />
          )}
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <PowerMapView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  badges={badges}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="shift-desc">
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
                Highlighted blocks are on the light path at this minute, with
                live readings on the map. Watch the exposure against its limit:
                once it is at the frame time, gain brightens the noise with the
                signal and SNR only falls with the light. The top chart draws
                every mode's SNR at the same lux, so you can see what a switch
                would buy
                {state?.antiFlicker ? ", and a fifth curve with anti-flicker off" : ""}. Sensor figures are illustrative; Dell does not
                publish them.
              </div>
            </div>
          </div>

          <aside className="controls">
            <ShiftControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              antiFlicker={Boolean(state?.antiFlicker)}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
            />
            <section className="an-panel">
              <h2>The call</h2>
              <label className="field">
                Scenario
                <select
                  className="scenario-select"
                  value={scenario}
                  onChange={(e) => {
                    stop();
                    setFlickerPick(null);
                    setScenario(e.target.value);
                    window.history.replaceState(null, "", `#scenario=${e.target.value}`);
                  }}
                >
                  {scenarios.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.title}
                    </option>
                  ))}
                </select>
              </label>
              <p className="mini">
                {scenarios.find((sc) => sc.id === scenario)?.summary ?? ""}
              </p>
              <label className="field">
                Anti-flicker
                <select
                  className="anti-flicker-select"
                  value={flickerPick ?? servedFlicker}
                  onChange={(e) => {
                    stop();
                    setFlickerPick(e.target.value as AntiFlicker);
                  }}
                >
                  <option value="off">off</option>
                  <option value="50">50 Hz mains</option>
                  <option value="60">60 Hz mains</option>
                </select>
              </label>
              <p className="mini">
                Lamps on mains power can pulse at twice the mains frequency, and
                the setting avoids stripes by exposing for whole pulses. Daylight
                does not pulse, but the setting applies to the whole call. Dell's
                user's guide names the 50 Hz / 60 Hz toggle; its default (off
                here) and its effect on exposure are the twin's assumptions.
              </p>
            </section>
            <ShiftCounters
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
