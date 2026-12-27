import { useEffect, useState } from "react";
import { HEARTBEAT_DEFAULTS, fetchHeartbeat } from "../api";
import { useLevel } from "../level";
import type { HeartbeatInputs, HeartbeatResponse } from "../types";

// The heartbeat window priced both ways (DCI-149): false stops a year against
// millimetres of distance. The backend (backend/app/heartbeat.py) computes
// every number; this panel only sends the inputs and draws the answer. The
// frame trace and its stop ledger are unchanged by anything here.

const MODEL_NAME: Record<string, string> = {
  independent: "Late beats, one at a time",
  pauses: "Pauses (exponential)",
  empirical: "Your measured histogram",
};

const n = (x: number, digits = 0) =>
  x.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: digits });

function perYear(x: number): string {
  if (x >= 100) return n(x);
  if (x >= 0.01) return n(x, 2);
  return x.toExponential(1);
}

export function WindowPanel({ stoppingMs }: { stoppingMs: number | null }) {
  const [inputs, setInputs] = useState<HeartbeatInputs>(HEARTBEAT_DEFAULTS);
  const [data, setData] = useState<HeartbeatResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const level = useLevel();

  useEffect(() => {
    let stale = false;
    fetchHeartbeat(stoppingMs === null ? inputs : { ...inputs, stoppingMs })
      .then((d) => {
        if (stale) return;
        setError(null);
        setData(d);
      })
      .catch((e) => {
        if (!stale) setError(String(e));
      });
    return () => {
      stale = true;
    };
  }, [inputs, level, stoppingMs]);

  const set = <K extends keyof HeartbeatInputs>(k: K, v: HeartbeatInputs[K]) =>
    setInputs((cur) => ({ ...cur, [k]: v }));

  const c = data?.chosen;
  const best = data?.plan[0];
  return (
    <section className="an-panel window-panel">
      <h2>Heartbeat window</h2>
      <label className="field">
        Lateness model
        <select
          className="window-model"
          value={inputs.model}
          onChange={(e) => set("model", e.target.value)}
        >
          {Object.entries(MODEL_NAME).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      {inputs.model === "independent" && (
        <label className="field">
          Chance a beat is late (estimate)
          <select value={inputs.q} onChange={(e) => set("q", Number(e.target.value))}>
            {[0.01, 0.001, 0.0001].map((q) => (
              <option key={q} value={q}>
                {q}
              </option>
            ))}
          </select>
        </label>
      )}
      {inputs.model === "pauses" && (
        <>
          <label className="field">
            Pauses a second (estimate)
            <input
              type="number"
              min={0.01}
              step={0.1}
              value={inputs.pauseRatePerS}
              onChange={(e) => e.target.value && set("pauseRatePerS", Number(e.target.value))}
            />
          </label>
          <label className="field">
            Mean pause, ms (estimate)
            <input
              type="number"
              min={0.1}
              step={0.5}
              value={inputs.pauseMeanMs}
              onChange={(e) => e.target.value && set("pauseMeanMs", Number(e.target.value))}
            />
          </label>
        </>
      )}
      {inputs.model === "empirical" && (
        <>
          <label className="field">
            ms late : count, comma separated
            <input
              className="window-histogram"
              type="text"
              placeholder="1:2400,2:800,5:300,10:60,20:8,40:1"
              value={inputs.histogram}
              onChange={(e) => set("histogram", e.target.value)}
            />
          </label>
          <label className="field">
            Hours observed
            <input
              type="number"
              min={0.01}
              step={0.5}
              value={inputs.histogramHours}
              onChange={(e) => e.target.value && set("histogramHours", Number(e.target.value))}
            />
          </label>
        </>
      )}
      <label className="field">
        Period, ms
        <select
          className="window-period"
          value={inputs.periodMs}
          onChange={(e) => set("periodMs", Number(e.target.value))}
        >
          {[1, 2, 5, 10, 20, 50].map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        Missed beats that trip: {inputs.beats}
        <input
          className="window-beats"
          type="range"
          min={1}
          max={30}
          value={inputs.beats}
          onChange={(e) => set("beats", Number(e.target.value))}
        />
      </label>
      <label className="field">
        Target, false stops a year
        <input
          type="number"
          min={0.001}
          step={0.5}
          value={inputs.targetPerYear}
          onChange={(e) => e.target.value && set("targetPerYear", Number(e.target.value))}
        />
      </label>
      <label className="field">
        Stop ledger
        <select
          className="window-mode"
          value={inputs.windowMode}
          onChange={(e) => set("windowMode", e.target.value)}
        >
          <option value="fixed">Today&apos;s window (fixed)</option>
          <option value="planned">The planner&apos;s window</option>
        </select>
      </label>

      {error && <div className="mini an-error">{error}</div>}
      {data && c && (
        <div className="window-readout" data-model={data.model}>
          <div className="stat">
            <span>model</span>
            <span>{MODEL_NAME[data.model]}</span>
          </div>
          <div className="stat">
            <span>window</span>
            <span>
              {n(c.windowMs)} ms ({n(c.beatsPerSecond)} beats a second)
            </span>
          </div>
          <div className="stat">
            <span>false stops a year</span>
            <span className="window-false" data-value={c.falseStopsPerYear}>
              {perYear(c.falseStopsPerYear)}
            </span>
          </div>
          <div className="stat">
            <span>hang to torque removed</span>
            <span>{n(c.stopLatencyMs)} ms</span>
          </div>
          <div className="stat">
            <span>hang to standstill</span>
            <span>{n(c.standstillMs)} ms</span>
          </div>
          <div className="stat">
            <span>distance, K·T</span>
            <span className="window-distance">{n(c.distanceMm)} mm</span>
          </div>
          {best ? (
            <p className="mini window-plan">
              Shortest window for {n(data.targetPerYear, 3)} false stop
              {data.targetPerYear === 1 ? "" : "s"} a year:{" "}
              <strong>
                {n(best.periodMs)} ms × {best.beats} = {n(best.windowMs)} ms
              </strong>
              , {n(best.standstillMs)} ms to standstill and {n(best.distanceMm)} mm.
              {data.plan[1]
                ? ` With a ${n(data.plan[1].periodMs)} ms period: ${n(data.plan[1].periodMs)} ms × ${data.plan[1].beats} = ${n(data.plan[1].windowMs)} ms.`
                : ""}
            </p>
          ) : (
            <p className="mini window-plan">
              No period from 2 to 20 ms meets the target with up to 64 beats.
            </p>
          )}
          <div className="mini">
            Stop ledger ({data.windowMode === "planned" ? "the planner's window" : "today's window"}):{" "}
            {data.stopLedger.map((l) => `${l.label} ${n(l.ms)} ms`).join(" · ")}; stop
            latency at the detect, stop and torque-removed steps{" "}
            {data.stopMsByStep.map((x) => `${n(x)} ms`).join(", ")}. The trace above keeps
            today&apos;s window.
          </div>
          <p className="mini">{data.note}</p>
        </div>
      )}
    </section>
  );
}
