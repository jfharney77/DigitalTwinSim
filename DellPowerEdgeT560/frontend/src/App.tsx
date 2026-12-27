import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAnatomy, fetchOffice, fetchTour } from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { TowerView } from "./components/TowerView";
import { DayControls } from "./components/DayControls";
import { DayCounters } from "./components/DayCounters";
import { LevelControl } from "./components/LevelControl";
import { ListenerCard } from "./components/ListenerCard";
import { RoomHeatCard } from "./components/RoomHeatCard";
import { AfterSixCard } from "./components/AfterSixCard";
import { FlowLayer, FlowLegend, ThemeToggle, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { SUPPLY_RATING_W, ledgerText } from "./socketLedger";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  AcousticRow,
  CategoryLimit,
  DayState,
  SupplyRow,
  TowerAnatomy,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

function clock(minutes: number): string {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return h > 0 ? `t+${h}h ${String(m).padStart(2, "0")}m` : `t+${m}m`;
}

function categoryText(c: number): string {
  return c > 5 ? "beyond 5" : String(c);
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
  const [trace, setTrace] = useState<DayState[]>([]);
  const [intro, setIntro] = useState<{ title: string; body: string } | null>(
    null,
  );
  const [tables, setTables] = useState<{
    categories: CategoryLimit[];
    acoustics: AcousticRow[];
    supplies: SupplyRow[];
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
    Promise.all([fetchAnatomy(), fetchOffice()])
      .then(([an, po]) => {
        setAnatomy(an);
        setTrace(po.trace);
        setViz(po.viz ?? null);
        setIntro({ title: po.introTitle, body: po.intro });
        setTables({
          categories: po.categories,
          acoustics: po.acoustics,
          supplies: po.supplies,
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
      // Linger on the long stage (eight office hours) so its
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
        <h1>PowerEdge T560</h1>
        <nav className="nav">
          <button
            className={page === "poweron" ? "active" : ""}
            onClick={() => setPage("poweron")}
          >
            A day in an office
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
            {state ? `${state.label} · ${clock(state.elapsedMinutes)}` : "—"}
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
                // The tour drives the same cursor the office-day page plays.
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
                      Office-day trace: <strong>{state.label}</strong> ·{" "}
                      {clock(state.elapsedMinutes)} (illustrative) · wall{" "}
                      {state.wallAmps.toFixed(2)} A of 12 A · sound{" "}
                      {state.soundBels !== null
                        ? `${state.soundBels.toFixed(1)} B (Dell)`
                        : "not published"}{" "}
                      · data-hall requirements {state.dataHallRequirements}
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
                  ledger={
                    state
                      ? { state, previous: trace[cursor - 1] ?? null }
                      : undefined
                  }
                  overlay={
                    <g className="ledger-flow">
                      <FlowLayer
                        paths={anatomy.flowPaths}
                        state={state}
                        trace={trace}
                        offset={2.5}
                      />
                    </g>
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={anatomy.flowPaths} state={state} trace={trace} />
              )}
              {state && (
                <p className="mini ledger-note">
                  {ledgerText(state, trace[cursor - 1] ?? null)} Cord width
                  follows the square root of the watts, so read the number,
                  not the width. Each supply&apos;s bar is its AC watts as a
                  share of its {SUPPLY_RATING_W} W rating, which Dell states
                  for DC output.
                </p>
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
                Highlighted blocks are the parts at work on this step. The
                faint outline is the chassis; outside it are the room&apos;s
                air and one wall socket, which for a tower are part of the
                design. The yellow lines are the two power cords, drawn solid
                while a supply has AC; the bar at the right is the current the
                socket gives. The dashed green lines are the air:
                from the room, through the fan wall, back to the room. The
                card slots stay dark because this build has nothing in them.
                Sound figures and supply ratings are Dell&apos;s; watts and
                times are illustrative. Click a block to pin what it is; the
                full tour lives under Guided tour.
              </div>
            </div>
            {trace.length > 0 && <ListenerCard stepIndex={cursor} />}
            {trace.length > 0 && <RoomHeatCard />}
            {trace.length > 0 && <AfterSixCard />}
            {tables && (
              <div className="an-card uc-build office-tables">
                <h3>The same server, by Dell&apos;s acoustics table</h3>
                <p className="mini">
                  Sound power (LwA,m, in bels) for the five columns of
                  Dell&apos;s T560 acoustical-performance table. The trace
                  follows the first. The category is this twin&apos;s
                  arithmetic against Dell&apos;s limits; categories 1 and 2
                  are offices, 4 and 5 are data centers. A bel is a factor
                  of ten in sound power.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Dell column</th>
                      <th>Idle</th>
                      <th>Operating</th>
                      <th>Idle, 28 °C</th>
                      <th>Max load, 35 °C</th>
                      <th>Category</th>
                      <th>Beside a desk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.acoustics.map((r) => (
                      <tr key={r.column}>
                        <td>{r.column}</td>
                        <td>
                          {r.idleBels.toFixed(1)} B · {r.idleDba} dB(A)
                        </td>
                        <td>
                          {r.operatingBels.toFixed(1)} B · {r.operatingDba} dB(A)
                        </td>
                        <td>{r.warmIdleBels.toFixed(1)} B</td>
                        <td>{r.hotMaxBels.toFixed(1)} B</td>
                        <td>{categoryText(r.category)}</td>
                        <td>{r.office ? "yes" : "no"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <p className="mini">
                  Dell&apos;s category limits, idle / operating:{" "}
                  {tables.categories
                    .map(
                      (c) =>
                        `${c.category} ${c.name} ${c.idleMaxBels.toFixed(1)} / ${c.operatingMaxBels.toFixed(1)} B`,
                    )
                    .join("; ")}
                  .
                </p>
                <h3>The same server, by what the wall can feed</h3>
                <p className="mini">
                  Dell&apos;s AC power supplies for the T560 and what each
                  gives at 100-120 V. The last column asks whether one runs
                  from a 120 V socket on a 15 A breaker, which carries 12 A
                  continuously.
                </p>
                <table>
                  <thead>
                    <tr>
                      <th>Supply</th>
                      <th>Cord</th>
                      <th>At 200-240 V</th>
                      <th>At 100-120 V</th>
                      <th>Max current there</th>
                      <th>Office socket</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tables.supplies.map((r) => (
                      <tr key={r.name}>
                        <td>
                          {r.name} {r.efficiency}
                        </td>
                        <td>{r.cord}</td>
                        <td>{r.highLineWatts} W</td>
                        <td>
                          {r.lowLineWatts !== null ? `${r.lowLineWatts} W` : "does not run"}
                        </td>
                        <td>{r.lowLineAmps !== null ? `${r.lowLineAmps} A` : "—"}</td>
                        <td>{r.officeOutlet ? "yes" : "no"}. {r.reason}</td>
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
            <DayCounters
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
