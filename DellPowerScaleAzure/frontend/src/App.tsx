import { FlowLayer, FlowLegend, TraceViz } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  DEFAULT_DAYS,
  fetchAnatomy,
  fetchExtend,
  fetchFailover,
  fetchScenarios,
  fetchTour,
} from "./api";
import { AnatomyPage, KIND_LABEL } from "./components/AnatomyPage";
import { CatalogPage } from "./components/CatalogPage";
import { UseCasePage } from "./components/UseCasePage";
import { HybridView } from "./components/HybridView";
import { SchedulePanel } from "./components/SchedulePanel";
import { ExtendControls } from "./components/ExtendControls";
import { ExtendCounters, formatElapsed } from "./components/ExtendCounters";
import { LevelControl } from "./components/LevelControl";
import { ThemeToggle } from "@twinsim/twin-ui";
import { useLevel } from "./level";
import { TourPlayer } from "@twinsim/twin-ui";
import type { TourResponse } from "@twinsim/twin-ui";
import type {
  Arithmetic,
  ClusterAnatomy,
  ExtendState,
  FailoverResponse,
  FailoverState,
  ScenarioInfo,
} from "./types";
import { Legend } from "@twinsim/twin-ui";

const MAX_DWELL = 6; // cap how long the UI lingers on a slow stage (pacing only)

type Page = "extend" | "anatomy" | "components" | "usecases" | "tour";

function pageFromHash(): Page {
  const h = window.location.hash;
  if (h.startsWith("#anatomy")) return "anatomy";
  if (h.startsWith("#components")) return "components";
  if (h.startsWith("#usecases")) return "usecases";
  if (h.startsWith("#tour")) return "tour";
  return "extend";
}

function scenarioFromHash(): string | null {
  const m = window.location.hash.match(/^#scenario=([a-z0-9-]+)/i);
  return m ? m[1] : null;
}

// Deep-link into the trace: #step=N (clamped) or #phase=<name> (first
// matching state), either alone or after #scenario=<id>&. Returns null when
// the hash names neither.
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

const PAGE_HASH: Record<Page, string> = {
  extend: "",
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

export function App() {
  // Deep-linkable pages: /#anatomy, /#components, /#usecases.
  const [page, setPage] = useState<Page>(pageFromHash);
  const scenarioRef = useRef<string | null>(scenarioFromHash());
  useEffect(() => {
    // Only overwrite the hash for top-level switches; pages append their own
    // deep-link segments (#anatomy/<region>, #tour/<step>, #step=N). The
    // namespace page's hash is empty, so check it explicitly.
    const want =
      page === "extend" && scenarioRef.current
        ? `scenario=${scenarioRef.current}`
        : PAGE_HASH[page];
    const h = window.location.hash;
    const onPage = want
      ? h.startsWith(`#${want}`)
      : !/^#(anatomy|components|usecases|tour|scenario)/.test(h);
    if (!onPage) window.location.hash = want;
    document.body.classList.add("dell-body");
  }, [page]);

  const [anatomy, setAnatomy] = useState<ClusterAnatomy | null>(null);
  const [trace, setTrace] = useState<ExtendState[]>([]);
  const [arithmetic, setArithmetic] = useState<Arithmetic | null>(null);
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

  // Which failover plays on the main page (#scenario=<id>); null is the
  // extension itself. The tour always uses the extension trace.
  const [scenario, setScenario] = useState<string | null>(scenarioFromHash);
  const [days, setDays] = useState(DEFAULT_DAYS);
  const [usdPerGb, setUsdPerGb] = useState<number | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [failover, setFailover] = useState<FailoverResponse | null>(null);
  scenarioRef.current = scenario;
  const liveScenario = page === "tour" ? null : scenario;
  const scen = liveScenario && failover?.scenario === liveScenario ? failover : null;
  // The charge is one multiplication, redone here when the reader edits the
  // price, so the hosted snapshot does not need a copy per price.
  const price = usdPerGb ?? scen?.egressUsdPerGb ?? 0;
  const scenTrace = useMemo<FailoverState[]>(
    () => scen?.trace.map((s) => ({ ...s, egressUsd: s.returnedTb * 1000 * price })) ?? [],
    [scen, price],
  );
  const shown: (ExtendState | FailoverState)[] = liveScenario ? scenTrace : trace;

  const traceRef = useRef<(ExtendState | FailoverState)[]>([]);
  traceRef.current = shown;
  const timer = useRef<number | null>(null);
  // Apply a #step=/#phase= deep link only on the first successful load — a
  // reading-level refetch must not yank the cursor back.
  const hashApplied = useRef(false);
  const dwell = useRef(0); // ticks remaining on the current (possibly slow) state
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
  // it back here — the clock lives in the frontend, never in the engine.
  useEffect(() => {
    Promise.all([fetchAnatomy(), fetchExtend()])
      .then(([an, ns]) => {
        setAnatomy(an);
        setTrace(ns.trace);
        setViz(ns.viz ?? null);
        setArithmetic(ns.arithmetic);
        if (!hashApplied.current) {
          hashApplied.current = true;
          const start = scenarioFromHash() ? null : initialStepFromHash(ns.trace);
          if (start !== null) setCursor(start);
        }
      })
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    fetchScenarios()
      .then(setScenarios)
      .catch((e) => setError(String(e)));
  }, [level]);

  // A new scenario is a new trace; a level or length change keeps the cursor.
  const placed = useRef<string | null>(null);
  useEffect(() => {
    if (!scenario) {
      placed.current = null;
      return;
    }
    let live = true;
    fetchFailover(scenario, days)
      .then((r) => {
        if (!live) return;
        setFailover(r);
        if (placed.current !== scenario) {
          placed.current = scenario;
          setCursor(initialStepFromHash(r.trace) ?? 0);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [scenario, days, level]);

  // The tour is fetched the first time its page opens, and again when the
  // reading level changes (the narration is leveled server-side).
  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    fetchTour()
      .then(setTour)
      .catch((e) => setTourError(String(e)));
  }, [level, tourWanted]);

  const state = shown[cursor] ?? null;
  const done = cursor >= shown.length - 1 && shown.length > 0;

  const run = useCallback(() => {
    if (timer.current !== null || shown.length === 0) return;
    setCursor((c) => (c >= shown.length - 1 ? 0 : c));
    setRunning(true);
    dwell.current = 0;
    const tick = () => {
      // Linger on the long stage (the first full sync over the WAN link)
      // so its real-world cost is visible.
      if (dwell.current > 1) {
        dwell.current -= 1;
        return;
      }
      setCursor((c) => {
        const next = c + 1;
        if (next >= shown.length - 1) {
          stop();
          return shown.length - 1;
        }
        dwell.current = Math.min(shown[next]?.cycleCost ?? 1, MAX_DWELL);
        return next;
      });
    };
    const ms = Math.max(40, 600 / speedRef.current);
    timer.current = window.setInterval(tick, ms);
  }, [shown, stop]);

  const step = useCallback(() => {
    stop();
    setCursor((c) => Math.min(c + 1, shown.length - 1));
  }, [shown, stop]);

  const reset = useCallback(() => {
    stop();
    setCursor(0);
  }, [stop]);

  // Follow the hash after load: in-page links (the use-case page's "Go
  // deeper" buttons), the back button, and a #step=/#phase= link typed into
  // an open tab all change the hash without remounting the app.
  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const next = scenarioFromHash();
      // Only the main page's own hashes say which trace to play.
      if (pageFromHash() === "extend") {
        setScenario(next);
        if (next === null) setCursor((c) => (placed.current ? 0 : c));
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

  const chooseScenario = useCallback(
    (id: string | null) => {
      stop();
      setCursor(0);
      setScenario(id);
      window.history.replaceState(
        null,
        "",
        id ? `#scenario=${id}` : window.location.pathname + window.location.search,
      );
    },
    [stop],
  );

  const down = new Set(state && "downRegions" in state ? state.downRegions : []);
  // Replication runs the other way on the way home, so the markers do too.
  const flowPaths = liveScenario
    ? (anatomy?.flowPaths ?? []).map((p) => ({ ...p, points: [...p.points].reverse() }))
    : (anatomy?.flowPaths ?? []);

  const selectedRegion =
    anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <div className="app dell">
      <header>
        <h1>Dell PowerScale for Azure</h1>
        <nav className="nav">
          <button
            className={page === "extend" ? "active" : ""}
            onClick={() => setPage("extend")}
          >
            Extending into Azure
          </button>
          <button
            className={page === "anatomy" ? "active" : ""}
            onClick={() => setPage("anatomy")}
          >
            Both sides, mapped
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
        {page === "extend" && (
          <span className="sub">
            {state ? `${state.label} · ${formatElapsed(state.elapsedMinutes)}` : "—"}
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
              // HybridView draws the map plus a margin and two caption
              // lines: (100 + 5) x (64 + 5 + 6.5).
              stageAspect={(tour.mapWidth + 5) / (tour.mapHeight + 11.5)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={(i) => {
                // The tour drives the same cursor the main page plays.
                stop();
                setCursor(i);
              }}
              renderStage={(stage) => (
                <HybridView
                  anatomy={anatomy}
                  active={stage.lit}
                  replicating={(state?.linkGbps ?? 0) > 0}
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
                      Trace: <strong>{state.label}</strong> ·{" "}
                      {formatElapsed(state.elapsedMinutes)} (illustrative) ·
                      format conversions {state.formatConversions} ·
                      application changes {state.applicationChanges}
                      {state.namespaces > 0
                        ? ` · file systems in Azure ${state.namespaces}`
                        : " · no cloud cluster yet"}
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

      {page === "extend" && (
        <>
          <div className="an-hero">
            <h2>The same file system, with the hardware deleted</h2>
            {level <= 2 ? (
              <p>
                Dell PowerScale is a storage system: several computers,
                called nodes, that together offer one big shared folder. The
                software that joins them is called OneFS. Usually you buy
                the nodes as boxes. This product is OneFS with no boxes. It
                runs on computers rented from Microsoft&apos;s cloud, Azure,
                and stores data on rented cloud disks. Dell first sold it in
                2024 as APEX File Storage for Microsoft Azure and now calls
                it PowerScale for Microsoft Azure. Because the cloud cluster
                runs the same software as the boxes at home, a folder copied
                from one to the other keeps its file names, its place in the
                folder tree and its permissions, and programs in the cloud
                open it the way they always have. Nothing is changed into
                another form and no program is rewritten. The costs are
                real: the first copy is slow because it crosses one network
                line, the rented disks are protected twice, and the cloud
                cluster cannot grow nearly as large as one made of boxes.
                The PowerScale twin explains the shared folder itself.
              </p>
            ) : (
              <p>
                Dell PowerScale for Microsoft Azure (launched in April 2024
                as APEX File Storage for Microsoft Azure) is OneFS, the
                PowerScale operating system, running on Azure virtual
                machines with managed disks in a customer&apos;s virtual
                network. OneFS does not know it is in a cloud. So when a
                directory is replicated from an on-premises cluster with
                SyncIQ, it arrives as the same tree, at the same path, with
                the same permissions, served over the same NFS, SMB and S3,
                and cloud GPUs mount it with no format conversion and no
                application change. The trace counts both, and both stay at
                zero. It also counts the costs: the first sync is bounded by
                the WAN link, OneFS protection is layered on disks Azure
                already keeps redundant, and the customer-managed edition
                stops at 18 nodes where an on-premises cluster reaches 252.
                Dell also runs a managed edition, which Microsoft reported
                generally available in September 2026. The PowerScale twin
                covers the file system; the PowerProtect twin covers why a
                replica is not a backup.
              </p>
            )}
            <button
              className="primary namespace-tour-link"
              onClick={() => setPage("tour")}
            >
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              <div className="btnrow fo-picker" role="group" aria-label="Which sequence to play">
                {[{ id: null, title: "Extend into Azure" }, ...scenarios].map((s) => (
                  <button
                    key={s.id ?? "extend"}
                    aria-pressed={scenario === s.id}
                    className={scenario === s.id ? "primary" : undefined}
                    onClick={() => chooseScenario(s.id)}
                  >
                    {s.title}
                  </button>
                ))}
              </div>
              {scen && (
                <div className="fo-intro">
                  <p>{scen.intro}</p>
                  <div className="btnrow" role="group" aria-label="Days of work in Azure">
                    {[1, 3, 7].map((d) => (
                      <button
                        key={d}
                        aria-pressed={days === d}
                        className={days === d ? "primary" : undefined}
                        onClick={() => setDays(d)}
                      >
                        {d === 1 ? "1 day in Azure" : `${d} days in Azure`}
                      </button>
                    ))}
                    <label className="fo-price">
                      Egress price, USD per GB{" "}
                      <input
                        type="number"
                        min={0}
                        max={1}
                        step={0.005}
                        value={price}
                        onChange={(e) => setUsdPerGb(Math.max(0, Number(e.target.value)))}
                      />
                    </label>
                  </div>
                  <p className="mini">
                    The starting price is Microsoft&apos;s list price for
                    metered ExpressRoute in Zone 1, read in December 2026.
                    Your region, plan or a VPN will differ.
                  </p>
                </div>
              )}
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <HybridView
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  replicating={(state?.linkGbps ?? 0) > 0}
                  selected={regionId}
                  onSelect={setRegionId}
                  regionLook={
                    down.size > 0
                      ? (id) => ({ opacity: down.has(id) ? 0.25 : 1, dx: 0, dy: 0 })
                      : undefined
                  }
                  glyphs={
                    state && arithmetic
                      ? { state, arithmetic, seed: liveScenario === null }
                      : undefined
                  }
                  overlay={
                    <FlowLayer
                      paths={flowPaths}
                      state={state}
                      trace={shown}
                      offset={2.5}
                    />
                  }
                />
              )}
              {anatomy && (
                <FlowLegend paths={flowPaths} state={state} trace={shown} />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              {!liveScenario && state && ["incremental", "attach", "steady"].includes(state.phase) && (
                <SchedulePanel level={level} />
              )}
              <TraceViz
                viz={liveScenario ? (scen?.viz ?? null) : viz}
                trace={shown}
                cursor={cursor}
                onCursor={(i) => {
                  stop();
                  setCursor(i);
                }}
              />
              <div className="mini an-hint">
                {liveScenario ? (
                  <>
                    Lit blocks are the parts working at this step. Dimmed
                    blocks are out of reach or destroyed. The copy home runs
                    right to left, the opposite way to the first sync.
                  </>
                ) : level <= 2 ? (
                  <>
                    Lit blocks are the parts working at this step. The left
                    side is the company&apos;s own building and it stays lit
                    the whole time, because nothing there is switched off or
                    moved. Watch the right side fill in from the bottom:
                    rented machines and disks, then the shared folder, then
                    the ways in. The step worth pausing on is the first
                    copy, when the narrow block in the middle lights up. It
                    is the slowest part of the whole story. Click a block to
                    see what it is.
                  </>
                ) : (
                  <>
                    Highlighted blocks are the parts doing work at this
                    step. The on-premises column stays lit throughout: this
                    is an extension, not a cutover. The Azure column fills
                    from the bottom up, and each block lands opposite a twin
                    of the same size. Pause on <em>replicate</em>, where the
                    link lights and the trace dwells longest, and on{" "}
                    <em>attach</em>, where cloud GPUs mount the path and the
                    link goes dark. Click a block to pin what it is; the
                    full map is under Both sides, mapped.
                  </>
                )}
              </div>
            </div>
          </div>

          <aside className="controls">
            <ExtendControls
              speed={speed}
              running={running}
              done={done}
              phaseLabel={state?.label ?? "—"}
              onSpeed={setSpeed}
              onRun={run}
              onPause={stop}
              onStep={step}
              onReset={reset}
              failover={liveScenario !== null}
            />
            <ExtendCounters
              state={state}
              stepIndex={cursor}
              arithmetic={arithmetic}
              stepCount={shown.length}
              level={level}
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
