import { useCallback, useEffect, useRef, useState } from "react";
import { TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { DEFAULT_SCENARIO, SCENARIO_IDS, fetchAnatomy, fetchConnector, fetchPower, fetchScenarios, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { CardView } from "./components/CardView";
import type { PinMark } from "./components/CardView";
import { PinCurrentPanel } from "./components/PinCurrentPanel";
import { barLabel, evenShareAmps, panelMode, pinBars, ratingFraction, wireLook, wireTint } from "./pinGlyphs";
import { PowerControls } from "./components/PowerControls";
import { PsuTable } from "./components/PsuTable";
import { PowerCounters, SenseTable, SharingTable } from "./components/PowerCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type { ScenarioInfo } from "./types";
import type { PowerResponse, PowerState, SenseRow, SharingRow, CardAnatomy, } from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "power" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "power";
}

const PAGE_HASH: Record<Page, string> = {
  power: "",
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

// Deep links on the trace page, alone or joined with "&":
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&phase=<name>
function hashParams(): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of window.location.hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

function scenarioFromHash(): string {
  const s = hashParams().scenario;
  return s && SCENARIO_IDS.includes(s) ? s : DEFAULT_SCENARIO;
}

// Where playback starts: both fall through pageFromHash() and land on the
// default page.
function initialStepFromHash(states: { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const { step, phase } = hashParams();
  if (step && /^\d+$/.test(step)) return Math.min(Number(step), states.length - 1);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase);
    return i >= 0 ? i : null;
  }
  return null;
}

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const [scenario, setScenario] = useState<string>(scenarioFromHash);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [scenarioInfo, setScenarioInfo] = useState<ScenarioInfo | null>(null);
  const scenarioRef = useRef(scenario);
  scenarioRef.current = scenario;
  useEffect(() => {
    // Only overwrite the hash for top-level switches; the landing page is
    // checked explicitly, since every hash starts with "#" + "".
    // Coming back to the trace page keeps a chosen failure scenario in the
    // address, so the link can be shared.
    const want =
      page === "power" && scenario !== DEFAULT_SCENARIO
        ? `scenario=${scenario}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page]);

  const [anatomy, setAnatomy] = useState<CardAnatomy | null>(null);
  const [trace, setTrace] = useState<PowerState[]>([]);
  const [viz, setViz] = useState<Viz | null>(null);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [senseRows, setSenseRows] = useState<SenseRow[]>([]);
  const [sharing, setSharing] = useState<SharingRow[]>([]);
  const [psu, setPsu] = useState<PowerResponse | null>(null);
  // Which sharing row the per-pin panel and the map's pin marks show.
  const [contacts, setContacts] = useState("even");
  const [withWire, setWithWire] = useState<{
    goodAmps: number;
    poorAmps: number;
    wireMohm: number;
    limitMohm: number;
  } | null>(null);
  useEffect(() => {
    // Four numbers from the connector model, for the panel's caveat. The
    // panel reads without them if the request fails.
    fetchConnector()
      .then((r) =>
        setWithWire({
          goodAmps: r.unevenGoodAmps,
          poorAmps: r.unevenPoorAmps,
          wireMohm: r.wireMohm,
          limitMohm: r.llcrLimitMohm,
        }),
      )
      .catch(() => setWithWire(null));
  }, []);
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
  // Apply the #step=/#phase= deep link once per scenario: a reading-level
  // refetch must not yank the cursor back, but a new scenario is a new trace
  // and starts from its own first step. The tour and every other page read
  // the happy path.
  const appliedFor = useRef<string | null>(null);
  const liveScenario = page === "power" ? scenario : DEFAULT_SCENARIO;
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<PowerState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchPower(liveScenario)])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setSenseRows(po.senseTable);
        setSharing(po.sharing);
        setPsu(po.psuTable ? po : null);
        setIntro({ title: po.introTitle, body: po.intro });
        setScenarioInfo(po.scenario ?? null);
        if (appliedFor.current !== liveScenario) {
          const first = appliedFor.current === null;
          appliedFor.current = liveScenario;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
          else if (!first) setCursor(0);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level, liveScenario]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch(() => setScenarios([])); // no picker; the happy path still plays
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
      // Linger on long stages (the hours at full power) so their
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
      const nextScenario = scenarioFromHash();
      if (nextScenario !== scenarioRef.current) {
        // A new trace: the fetch effect places the cursor when it arrives.
        stop();
        setScenario(nextScenario);
        return;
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

  // The picker: a new scenario is a new trace, so playback stops and the
  // address changes to a link that reopens it.
  const chooseScenario = (id: string) => {
    stop();
    window.history.replaceState(
      null,
      "",
      id === DEFAULT_SCENARIO
        ? window.location.pathname + window.location.search
        : `#scenario=${id}`,
    );
    setScenario(id);
  };
  const failing = page === "power" ? scenarioInfo : null;

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  // The per-pin picture: the API's sharing rows, live on the steps that
  // carry the load those rows describe.
  const sharingRow = sharing.find((r) => r.id === contacts) ?? sharing[0] ?? null;
  const evenAmps = evenShareAmps(sharing) ?? 0;
  const pinMode = sharingRow ? panelMode(state?.connectorWatts, sharingRow) : "empty";
  const pinMarks: PinMark[] | undefined =
    sharingRow && pinMode === "full"
      ? pinBars(sharingRow).map((b, i) => ({
          fraction: b.fraction,
          ratingFraction: ratingFraction(sharingRow.pinRatingAmps),
          over: b.over,
          ...wireLook(wireTint(sharingRow, evenAmps)[i]),
          label: barLabel(b, sharingRow.pinRatingAmps),
        }))
      : undefined;

  return (
    <div className="app dell">
      <header>
        <h1>NVIDIA GeForce RTX 5090</h1>
        <nav className="nav">
          <button
            className={page === "power" ? "active" : ""}
            onClick={() => setPage("power")}
          >
            One connector
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the card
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
        {page === "power" && (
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
              // CardView draws 105 x 71: the map plus margins and labels.
              stageAspect={105 / 71}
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
                <CardView
                  anatomy={anatomy}
                  active={stage.lit}
                  selected={regionId}
                  onSelect={(id) => {
                    setRegionId(id);
                    if (id) stage.onRegionClick(id);
                  }}
                  camera={stage.viewBox}
                  regionLook={stage.regionLook}
                  load={
                    state && state.activeLimitWatts > 0
                      ? state.connectorWatts / state.activeLimitWatts
                      : 0
                  }
                />
              )}
              aside={
                <>
                  {state && (
                    <p className="tour-trace">
                      Power trace: <strong>{state.label}</strong> · t+
                      {state.elapsedSeconds}s (illustrative) · connector{" "}
                      {state.connectorWatts} W · sustained above the sensed limit{" "}
                      {state.wattsDrawnAboveSensedLimit} W · pins measured
                      individually {state.pinsMonitoredIndividually} of 6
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

      {page === "power" && (
        <>
          <div className="an-hero">
            <h2>{failing ? failing.name : (intro?.title ?? "")}</h2>
            <p>{failing ? failing.summary : (intro?.body ?? "")}</p>
            {failing && (
              <p className="scenario-basis">{failing.basis}</p>
            )}
            {scenarios.length > 1 && (
              <label className="field scenario-pick">
                Scenario
                <select
                  value={scenario}
                  onChange={(event) => chooseScenario(event.target.value)}
                >
                  {scenarios.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.name}
                    </option>
                  ))}
                </select>
              </label>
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
                <CardView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  failed={new Set(state?.failedRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  load={
                    state && state.activeLimitWatts > 0
                      ? state.connectorWatts / state.activeLimitWatts
                      : 0
                  }
                  pinMarks={pinMarks}
                />
              )}
              {sharingRow && evenAmps > 0 && (
                <PinCurrentPanel
                  rows={sharing}
                  contacts={contacts}
                  onContacts={setContacts}
                  mode={pinMode}
                  stepAmps={state?.connectorAmps ?? 0}
                  evenAmps={evenAmps}
                  withWire={withWire}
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
                Highlighted blocks are the parts carrying power at this
                step. The bar along the cable is the limit the sense pins
                state: the lit share is what the connector carries, the
                dark share is headroom. Watch the order: the sense pins are
                read while the six power pins are still dark. Then watch
                what never lights: nothing sits between any one pin and the
                single plane above them. At full power each pin also shows
                its own current: a bar at its foot with a tick at the rating,
                and a wire below coloured by its heat. Click a block to pin what it is;
                the full tour lives under Guided tour.
              </div>
            </div>
          </div>

          <aside className="controls">
            <PowerControls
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
            <PowerCounters
              viz={viz}
              trace={trace}
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
            />
            {psu?.psuTable && psu.supply && (
              <PsuTable rows={psu.psuTable} supply={psu.supply} note={psu.psuNote ?? ""} />
            )}
            <SenseTable rows={senseRows} />
            <SharingTable rows={sharing} />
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
