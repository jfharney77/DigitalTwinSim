import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchOffice, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { TowerView } from "./components/TowerView";
import { DayControls } from "./components/DayControls";
import { YearCounters, hours } from "./components/YearCounters";
import { LevelControl } from "./components/LevelControl";
import { FlowLayer, FlowLegend, ThemeToggle, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  AmbientRow,
  BuildRow,
  Constant,
  OfficeState,
  PsuRow,
  TowerAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

function day(state: OfficeState): string {
  return `day ${state.elapsedDays}`;
}

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "poweron" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "poweron";
}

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

  const [anatomy, setAnatomy] = useState<TowerAnatomy | null>(null);
  const [trace, setTrace] = useState<OfficeState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [tables, setTables] = useState<{
    builds: BuildRow[];
    supplies: PsuRow[];
    ambient: AmbientRow[];
    constants: Constant[];
  } | null>(null);
  const [viz, setViz] = useState<Viz | null>(null);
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
  // Apply the #step=/#phase= deep-link only on the first load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const speedRef = useRef(speed);
  speedRef.current = speed;
  const traceRef = useRef<OfficeState[]>([]);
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
    Promise.all([fetchAnatomy(), fetchOffice()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setTables({
          builds: po.builds,
          supplies: po.supplies,
          ambient: po.ambient,
          constants: po.constants,
        });
        if (!hashApplied.current) {
          hashApplied.current = true;
          const s = initialStepFromHash(po.trace);
          if (s !== null) setCursor(s);
        }
      })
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
      // Linger on the long stages (office hours, the wait for a part) so
      // their real-world cost is visible.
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

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>PowerEdge T160</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            A year at a branch office
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Inside the tower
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
        {page === "poweron" && (
          <span className="sub">
            {state ? `${state.label} · ${day(state)}` : "—"}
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
              // TowerView draws 105 x 61: the map plus margins and labels.
              stageAspect={105 / 61}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the landing page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <TowerView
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
                      Year trace: <strong>{state.label}</strong> ·{" "}
                      {day(state)} (illustrative) · parts with no spare{" "}
                      {state.exposedSinglePoints} · downtime{" "}
                      {hours(state.downtimeHours)} · wall {state.wallWatts} W ·
                      ambient headroom {state.ambientHeadroomC} °C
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
                <TowerView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  selected={regionId}
                  onSelect={setRegionId}
                  overlay={
                    <FlowLayer
                      paths={anatomy.flowPaths}
                      state={state}
                      trace={trace}
                      offset={2.5}
                    />
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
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
                Highlighted blocks are the parts at work on this step. Dark
                blocks marked optional, and the empty bays, sockets and
                slots, are things this build was bought without. The faint
                outline is the chassis; outside it are the room&apos;s air and
                one wall socket. The yellow line is the one power cord, drawn
                solid while the supply has AC. The dashed green lines are the
                air, from the room and back to it, drawn while the fan turns.
                Efficiency targets and ambient limits are Dell&apos;s; watts,
                hours and days are illustrative. Click a block to pin what it
                is; the full tour lives under Guided tour.
              </div>
            </div>
            {tables && (
              <div className="an-card uc-build office-tables" data-tables="builds">
                <h3>The same year, six ways to buy and look after the box</h3>
                <p className="mini">
                  Each row is the engine run on another build: the same
                  supply fault on day 200, the same drive fault on day 290,
                  the same 38 °C closet. The first row is the trace. No row
                  stays up through the supply fault, and no row reads less
                  than two. Hours and kWh are illustrative.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Build</th>
                      <th>Parts with no spare</th>
                      <th>Supply fault</th>
                      <th>Drive fault</th>
                      <th>Down in the year</th>
                      <th>kWh in the year</th>
                      <th>Closet at 38 °C</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.builds.map((r) => (
                      <tr key={r.id} data-build={r.id}>
                        <td>
                          <strong>{r.name}</strong>
                          {r.traced ? " (traced)" : ""}. {r.psu}, {r.ambientClass};{" "}
                          {r.storage}; {r.repair}. {r.summary}
                        </td>
                        <td>
                          {r.exposedSinglePoints}: {r.exposed.join(", ")}
                        </td>
                        <td>
                          {r.psuFaultDown ? "down" : "up"}, {hours(r.psuFaultHours)}
                        </td>
                        <td>{hours(r.driveFaultHours)}</td>
                        <td>{hours(r.downtimeHours)}</td>
                        <td>{r.yearKwh}</td>
                        <td>
                          {r.closetInSpec
                            ? `in specification by ${r.closetHeadroomC} °C`
                            : `${-r.closetHeadroomC} °C over the limit`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <h3>The two supplies, at the loads this server runs at</h3>
                <p className="mini">
                  The efficiency targets are Dell&apos;s, at 115 V AC, and its
                  table has no figure below 20% load. The wall watts are this
                  twin&apos;s arithmetic on them for an illustrative idle and
                  office-hours load. Where a load is below 20% of the rating
                  the 20% target is held and the result is marked as a best
                  case.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Supply</th>
                      <th>Dell target at 20 / 50 / 100% load</th>
                      <th>Idle</th>
                      <th>Office hours</th>
                      <th>kWh in the year</th>
                      <th>Max heat, max current</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.supplies.map((r) => (
                      <tr key={r.id} data-psu={r.id}>
                        <td>
                          {r.name} {r.efficiencyClass}
                        </td>
                        <td>
                          {r.target20Percent} / {r.target50Percent} /{" "}
                          {r.target100Percent}%
                        </td>
                        <td>
                          {r.idleWallWatts} W at {r.idleLoadPercent}% load
                          {r.idlePublished ? "" : ", below the published range"}
                        </td>
                        <td>
                          {r.workWallWatts} W at {r.workLoadPercent}% load
                          {r.workPublished ? "" : ", below the published range"}
                        </td>
                        <td>
                          {r.yearKwh}
                          {r.yearKwhIsBestCase ? ", a best case" : ""}
                        </td>
                        <td>
                          {r.heatBtuPerHour} BTU/hr, {r.maxAmpsLowLine} A at
                          100-120 V
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <h3>The same closet, by the ambient class ordered</h3>
                <p className="mini">
                  The ranges and restrictions are Dell&apos;s, at or below
                  900 m. The closet temperature is illustrative.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Class</th>
                      <th>Continuous operation</th>
                      <th>Offered as</th>
                      <th>Restrictions</th>
                      <th>In the closet</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.ambient.map((r) => (
                      <tr key={r.ambientClass} data-ambient={r.ambientClass}>
                        <td>{r.ambientClass}</td>
                        <td>
                          {r.minC} to {r.maxC} °C
                        </td>
                        <td>{r.offeredAs}</td>
                        <td>{r.restrictions}</td>
                        <td>
                          {r.closetInSpec
                            ? `in specification by ${r.closetHeadroomC} °C at ${r.closetTempC} °C`
                            : `${-r.closetHeadroomC} °C over at ${r.closetTempC} °C`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <h3>Where each number comes from</h3>
                <p className="mini">
                  Every constant the engine uses. &quot;Dell&quot; rows are
                  from Dell&apos;s technical guide; the rest are estimates and
                  say why.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Constant</th>
                      <th>Value</th>
                      <th>Basis</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.constants.map((c) => (
                      <tr key={c.name}>
                        <td>{c.name}</td>
                        <td>
                          {c.value} {c.unit}
                        </td>
                        <td>
                          {c.estimated ? (
                            c.source
                          ) : (
                            <>
                              Dell:{" "}
                              <a
                                href={c.source.split(" ")[0]}
                                target="_blank"
                                rel="noreferrer"
                              >
                                technical guide
                              </a>
                              {c.source.slice(c.source.indexOf(" "))}
                            </>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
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
            <YearCounters
              state={state}
              stepIndex={cursor}
              stepCount={trace.length}
              viz={viz}
              trace={trace}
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
