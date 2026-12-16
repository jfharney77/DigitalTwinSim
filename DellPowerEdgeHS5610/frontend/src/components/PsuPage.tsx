import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Legend, TraceViz } from "@twinsim/twin-ui";
import { fetchPsuService } from "../api";
import { useLevel } from "../level";
import type { PsuResponse, ServerAnatomy } from "../types";
import { KIND_LABEL } from "./AnatomyPage";
import { FaultPlanner } from "./FaultPlanner";
import { ServerView } from "./ServerView";
import { ServiceControls } from "./ServiceControls";
import { Column } from "./ServiceCounters";

function stepFromHash(): number {
  const m = window.location.hash.match(/&step=(\d+)$/);
  return m ? Number(m[1]) : 0;
}

// The service page for #scenario=psu-fails: one repair, three options.
export function PsuPage({ anatomy, picker }: { anatomy: ServerAnatomy | null; picker: ReactNode }) {
  const [data, setData] = useState<PsuResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cursor, setCursor] = useState(stepFromHash);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(8);
  const [regionId, setRegionId] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    fetchPsuService()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);

  useEffect(() => {
    const onHash = () => {
      setRunning(false);
      setCursor(stepFromHash());
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const trace = data?.trace ?? [];
  const last = Math.max(0, trace.length - 1);
  const at = Math.min(cursor, last);
  const state = trace[at] ?? null;
  const done = trace.length > 0 && at >= last;

  // The clock lives here; the trace is fixed. A slow step lingers.
  useEffect(() => {
    if (!running) return;
    if (at >= last) {
      setRunning(false);
      return;
    }
    const ms = Math.max(40, 600 / speed) * Math.max(1, state?.cycleCost ?? 1);
    const t = window.setTimeout(() => setCursor(at + 1), ms);
    return () => window.clearTimeout(t);
  }, [running, at, last, speed, state]);

  const run = useCallback(() => {
    if (done) setCursor(0);
    setRunning(true);
  }, [done]);

  const region = anatomy?.regions.find((r) => r.id === regionId) ?? null;

  return (
    <>
      <div className="an-hero">
        {picker}
        <h2>{data?.introTitle ?? ""}</h2>
        <p>{data?.intro ?? ""}</p>
      </div>
      <div className="stage">
        <div className="an-card">
          {error && <div className="mini an-error">{error}</div>}
          {anatomy && (
            <ServerView
              anatomy={anatomy}
              active={new Set(state?.activeRegions ?? [])}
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
            viz={data?.viz ?? null}
            trace={trace}
            cursor={at}
            onCursor={(i) => {
              setRunning(false);
              setCursor(i);
            }}
          />
        </div>
        {data && <FaultPlanner policies={data.policies} />}
        {data && (
          <section className="an-card svc-checks">
            <h2>What this scenario assumes</h2>
            <ul>
              {data.assumptions.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
            <p className="mini">
              Dell&apos;s service manual gives the supplies&apos; place at the rear and the removal steps,
              including removal with the system powered on when the supplies are redundant.
            </p>
          </section>
        )}
      </div>

      <aside className="controls">
        <ServiceControls
          speed={speed}
          running={running}
          done={done}
          phaseLabel={state?.label ?? ""}
          onSpeed={setSpeed}
          onRun={run}
          onPause={() => setRunning(false)}
          onStep={() => {
            setRunning(false);
            setCursor(Math.min(at + 1, last));
          }}
          onReset={() => {
            setRunning(false);
            setCursor(0);
          }}
          note="Run plays back a fixed sequence of steps computed by the backend. Step moves all three options at once."
        />
        <div className="an-panel">
          <h2>Telemetry</h2>
          <div className="stat">
            <span>step</span>
            <span>{trace.length > 0 ? `${at + 1} / ${trace.length}` : "0 / 0"}</span>
          </div>
          {state && data && (
            <>
              {data.policies.map((p) => (
                <Column key={p.id} title={p.name} b={state[p.id]} downtime={state[p.id].downtimeMinutes} />
              ))}
            </>
          )}
        </div>
        {region && (
          <section className="an-panel">
            <h2>{region.label}</h2>
            <p className="an-desc">{region.description}</p>
          </section>
        )}
        {anatomy && (
          <section className="an-panel">
            <Legend regions={anatomy.regions} kindLabel={(k) => (KIND_LABEL as Record<string, string>)[k] ?? k} />
          </section>
        )}
      </aside>
    </>
  );
}
