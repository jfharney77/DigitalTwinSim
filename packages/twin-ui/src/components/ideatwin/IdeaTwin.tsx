import { useCallback, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import type { TourResponse } from "../tour";
import { TourPlayer } from "../tour";
import { AskPanel } from "../ask";
import { ControlPanel } from "../ControlPanel";
import { MetricReadout } from "../MetricReadout";
import { Legend } from "../legend";
import { TraceViz } from "../charts";
import { IdeaMap } from "./IdeaMap";
import { LedgerBook, LedgerStrip } from "./LedgerBook";
import { ToneKey } from "./ToneKey";
import { WhatIfPanel } from "./WhatIfPanel";
import { defaultPicks, hashFor, picksFromHash, stepFromHash } from "./hash";
import { InsidePage, OptionsPage, UseCasesPage } from "./pages";
import type { IdeaAnatomy, IdeaCategory, IdeaResponse, IdeaUseCase } from "./types";

const MAX_DWELL = 6; // cap how long the page lingers on one step (pacing only)

/** What a twin's api.ts provides: its own backend, read through apiFetch. */
export interface IdeaApi {
  anatomy: () => Promise<IdeaAnatomy>;
  trace: () => Promise<IdeaResponse>;
  catalog: () => Promise<IdeaCategory[]>;
  useCases: () => Promise<IdeaUseCase[]>;
  tour: () => Promise<TourResponse>;
}

export interface IdeaTwinProps {
  /** The product's name, for the header. */
  title: string;
  api: IdeaApi;
  /** The twin's reading-level store (src/level.ts). */
  useLevel: () => number;
  /** The header's controls: the twin's LevelControl and the ThemeToggle. */
  controls: ReactNode;
}

type Page = "trace" | "anatomy" | "components" | "usecases" | "tour";
const PAGES: { id: Page; label: string }[] = [
  { id: "trace", label: "Step by step" },
  { id: "anatomy", label: "What is where" },
  { id: "components", label: "Options" },
  { id: "usecases", label: "Use cases" },
  { id: "tour", label: "Guided tour" },
];

function pageFromHash(): Page {
  const h = window.location.hash;
  return PAGES.find((p) => p.id !== "trace" && h.startsWith(`#${p.id}`))?.id ?? "trace";
}

// Deep link into the guided tour: /#tour/<stepId>.
function tourStepFromHash(): string | null {
  return window.location.hash.match(/^#tour\/([a-z0-9-]+)$/i)?.[1] ?? null;
}

/**
 * The whole page of a one-idea twin (backend: twinkit/oneidea.py): the trace
 * over the map, the ledger beside it, the reader's own numbers under it, the
 * Inside, Options and Use cases pages, and the tour. A twin passes its API, its
 * reading-level store and its name; everything else is data.
 */
export function IdeaTwin({ title, api, useLevel, controls }: IdeaTwinProps) {
  const [page, setPage] = useState<Page>(pageFromHash);
  const [anatomy, setAnatomy] = useState<IdeaAnatomy | null>(null);
  const [response, setResponse] = useState<IdeaResponse | null>(null);
  const [cursor, setCursor] = useState(0);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(5);
  const [regionId, setRegionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tour, setTour] = useState<TourResponse | null>(null);
  const tourStart = useRef<string | null>(tourStepFromHash());
  const [tourKey, setTourKey] = useState(0);
  const level = useLevel();
  const trace = response?.trace ?? [];
  const traceRef = useRef(trace);
  traceRef.current = trace;
  const hashApplied = useRef(false);
  const whatIf = response?.whatIf ?? null;
  const whatIfRef = useRef(whatIf);
  whatIfRef.current = whatIf;
  const [picks, setPicks] = useState<number[] | null>(null); // null: as the panel came
  const [linked, setLinked] = useState(false);

  useEffect(() => {
    document.body.classList.add("dell-body");
    if (pageFromHash() !== page) window.location.hash = page === "trace" ? "" : page;
  }, [page]);

  useEffect(() => {
    let live = true;
    Promise.all([api.anatomy(), api.trace()])
      .then(([an, tr]) => {
        if (!live) return;
        setAnatomy(an);
        setResponse(tr);
        // A deep link places the cursor once; a change of reading level does not move it.
        if (!hashApplied.current) {
          hashApplied.current = true;
          setCursor(stepFromHash(window.location.hash, tr.trace) ?? 0);
          const asked = picksFromHash(window.location.hash, tr.whatIf);
          setPicks(asked);
          setLinked(asked !== null);
        }
      })
      .catch((e) => live && setError(String(e)));
    return () => {
      live = false;
    };
  }, [api, level]);

  const tourWanted = page === "tour" || tour !== null;
  useEffect(() => {
    if (!tourWanted) return;
    api.tour().then(setTour).catch((e) => setError(String(e)));
  }, [api, level, tourWanted]);

  // The clock. The engine has none: this plays back a trace that is finished.
  const last = trace.length - 1;
  useEffect(() => {
    if (!running || last < 0) return;
    if (cursor >= last) {
      setRunning(false);
      return;
    }
    const held = Math.min(traceRef.current[cursor]?.cycleCost ?? 1, MAX_DWELL);
    const t = window.setTimeout(() => setCursor((c) => Math.min(c + 1, last)), Math.max(120, (held * 4000) / speed));
    return () => window.clearTimeout(t);
  }, [running, cursor, speed, last]);

  const goTo = useCallback((i: number) => {
    setRunning(false);
    setCursor(i);
  }, []);
  const run = () => {
    if (cursor >= last) setCursor(0);
    setRunning(true);
  };

  useEffect(() => {
    const onHash = () => {
      setPage(pageFromHash());
      const beat = tourStepFromHash();
      if (beat !== null && beat !== tourStart.current) {
        tourStart.current = beat;
        setTourKey((k) => k + 1);
      }
      const start = stepFromHash(window.location.hash, traceRef.current);
      if (start !== null) goTo(start);
      const asked = picksFromHash(window.location.hash, whatIfRef.current);
      if (asked) setPicks(asked);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [goTo]);

  // The reader's own what-if choices stay in the address, so a reload or a copied link opens on them.
  useEffect(() => {
    if (page !== "trace" || !whatIf || !picks) return;
    const to = hashFor(cursor, picks, whatIf);
    if (to) window.history.replaceState(null, "", to);
    else if (window.location.hash.includes("if=")) window.history.replaceState(null, "", `#step=${cursor}`);
  }, [page, whatIf, picks, cursor]);

  const colours = response?.colours;
  const state = trace[cursor] ?? null;
  const selected = anatomy?.regions.find((r) => r.id === regionId) ?? null;
  const phaseName = state ? (state.phase === "setup" ? "getting ready" : (response?.actTitle ?? state.phase)) : "";
  const legend = anatomy && <Legend regions={anatomy.regions} kindLabel={(k) => anatomy.kindLabels[k] ?? k} dashed="Not in use, or not there" />;

  return (
    <div className="app dell idea tw-viz">
      <header>
        <h1>{title}</h1>
        <nav className="nav">
          {PAGES.map((p) => (
            <button key={p.id} className={page === p.id ? "active" : ""} onClick={() => setPage(p.id)}>
              {p.label}
            </button>
          ))}
        </nav>
        {page === "trace" && <span className="sub">{state ? `${state.when} · ${state.label}` : ""}</span>}
        {controls}
      </header>

      {page === "anatomy" && <InsidePage api={api} level={level} />}
      {page === "components" && <OptionsPage api={api} level={level} title={title} />}
      {page === "usecases" && <UseCasesPage api={api} level={level} />}

      {page === "tour" && (
        <div className="tour-page">
          {error && <div className="mini an-error">{error}</div>}
          {tour && anatomy && (
            <TourPlayer
              key={tourKey}
              tour={tour.tour}
              layers={tour.layers}
              bounds={{ width: tour.mapWidth, height: tour.mapHeight }}
              stageAspect={(anatomy.width + 5) / (anatomy.height + 9)}
              regions={anatomy.regions}
              initialStepId={tourStart.current}
              onStepChange={(id) => {
                tourStart.current = id;
                window.history.replaceState(null, "", `#tour/${id}`);
              }}
              onTraceCursor={goTo}
              renderStage={(stage) => (
                <IdeaMap
                  anatomy={anatomy}
                  active={stage.lit}
                  looks={state?.looks}
                  lines={state?.lines}
                  bars={state?.bars}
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
                      On the map: <strong>{state.label}</strong>, {state.when}
                    </p>
                  )}
                  {state?.ledger && <LedgerBook ledger={state.ledger} colours={colours} heading="h3" />}
                  {state && colours && <ToneKey state={state} colours={colours} heading="h3" />}
                  {selected && (
                    <div>
                      <h2>{selected.label}</h2>
                      <p className="tour-trace">{selected.description}</p>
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
            <h2>{response?.actTitle ?? title}</h2>
            <p>{response?.intro}</p>
            <button className="primary idea-tour-link" onClick={() => setPage("tour")}>
              Guided tour
            </button>
          </div>
          <div className="stage">
            <div className="an-card">
              {error && <div className="mini an-error">{error}</div>}
              {anatomy && (
                <IdeaMap
                  anatomy={anatomy}
                  active={new Set(state?.activeRegions ?? [])}
                  looks={state?.looks}
                  lines={state?.lines}
                  bars={state?.bars}
                  selected={regionId}
                  onSelect={setRegionId}
                />
              )}
              {state && (
                <div className="poweron-desc">
                  <strong>{state.label}.</strong> {state.description}
                </div>
              )}
              <TraceViz viz={null} trace={trace} cursor={cursor} onCursor={goTo} />
              <LedgerStrip trace={trace} colours={colours} cursor={cursor} onCursor={goTo} />
            </div>
            {whatIf && (
              <WhatIfPanel whatIf={whatIf} colours={colours} picks={picks ?? defaultPicks(whatIf)} onPicks={setPicks} linked={linked} />
            )}
          </div>

          <aside className="controls">
            <ControlPanel
              running={running}
              done={cursor >= last && last > 0}
              speed={speed}
              status={state?.label ?? ""}
              onRun={run}
              onPause={() => setRunning(false)}
              onStep={() => goTo(Math.min(cursor + 1, Math.max(last, 0)))}
              onReset={() => goTo(0)}
              onSpeed={setSpeed}
              note="The steps are worked out beforehand. Run plays them back; how long a step stays says nothing about how long it takes."
            />
            <MetricReadout
              title="This step"
              metrics={[
                { label: "part", value: phaseName },
                { label: "step", value: last >= 0 ? `${cursor + 1} / ${last + 1}` : "" },
                { label: "when", value: state?.when ?? "" },
                ...(state?.readouts ?? []).map((r) => ({ label: r.label, value: r.value, hero: true })),
              ]}
            />
            {state?.ledger && (
              <section className="an-panel">
                <LedgerBook ledger={state.ledger} colours={colours} />
              </section>
            )}
            {state && colours && (
              <section className="an-panel">
                <ToneKey state={state} colours={colours} />
              </section>
            )}
            {state && (
              <AskPanel
                step={state.step}
                stepLabel={state.label}
                level={level}
                onGoToStep={(id) => {
                  const i = trace.findIndex((s) => s.step === id);
                  if (i >= 0) goTo(i);
                }}
              />
            )}
            {selected && (
              <section className="an-panel">
                <h2>{selected.label}</h2>
                <p className="an-desc">{selected.description}</p>
              </section>
            )}
            {legend && <section className="an-panel">{legend}</section>}
          </aside>
        </>
      )}
    </div>
  );
}
