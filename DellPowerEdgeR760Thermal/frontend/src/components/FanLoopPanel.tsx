import { useEffect, useState } from "react";
import { fetchFanLoop } from "../api";
import { controllerName, sparkPath } from "../fanLoop";
import type { FanController, FanLoopResponse, Scenario } from "../types";

// Why the fans hunt (DCI-098): the current scenario under each fan
// controller, drawn as fan-speed lines on one axis, with the totals and
// what the integral loop's equations predict. Numbers come from POST
// /api/fanloop; this component only draws them.

const W = 300;
const H = 90;
const COLOR: Record<FanController, string> = {
  integral: "#c8281e",
  pi: "#2596be",
  "pi-fixed": "#7a7a7a",
};

export function FanLoopPanel({
  scenario,
  level,
  cursor,
}: {
  scenario: Scenario;
  level: number;
  cursor: number;
}) {
  const [data, setData] = useState<FanLoopResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const plain = level <= 2;

  useEffect(() => {
    let live = true;
    const id = window.setTimeout(() => {
      fetchFanLoop(scenario)
        .then((r) => {
          if (!live) return;
          setData(r);
          setError(null);
        })
        .catch((e) => live && setError(String(e)));
    }, 250);
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [scenario, level]);

  if (error) return <div className="mini an-error">Fan-loop comparison unavailable: {error}</div>;
  if (!data) return <div className="mini fan-loop-panel">Running the scenario under each fan controller…</div>;

  const p = data.prediction;
  const all = data.runs.flatMap((r) => r.fanRpmPct);
  const lo = Math.max(0, Math.floor(Math.min(...all) / 10) * 10);
  const hi = Math.min(100, Math.ceil(Math.max(...all) / 10) * 10);
  const n = data.runs[0]?.fanRpmPct.length ?? 1;
  const cx = n > 1 ? (Math.min(cursor, n - 1) / (n - 1)) * W : 0;

  return (
    <div className="mini fan-loop-panel">
      <h3>{plain ? "The same run with three fan rules" : "Fan controllers compared"}</h3>
      <svg
        className="fan-loop-chart"
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={`Fan speed against time under ${data.runs.length} controllers, ${lo} to ${hi} percent`}
      >
        <rect x={0} y={0} width={W} height={H} fill="none" stroke="currentColor" strokeOpacity={0.2} />
        {data.runs.map((r) => (
          <path
            key={r.controller}
            className={`fan-loop-line fan-loop-${r.controller}`}
            d={sparkPath(r.fanRpmPct, W, H, lo, hi)}
            fill="none"
            stroke={COLOR[r.controller]}
            strokeWidth={r.controller === "integral" ? 1.5 : 1.2}
          />
        ))}
        <line x1={cx} x2={cx} y1={0} y2={H} stroke="currentColor" strokeOpacity={0.4} />
      </svg>
      <div className="fan-loop-axis">fan speed {lo}–{hi}% · 0 to {n - 1} s</div>
      <table className="fan-loop-runs">
        <thead>
          <tr>
            <th>{plain ? "rule" : "controller"}</th>
            <th>{plain ? "direction changes" : "reversals"}</th>
            <th>fan energy</th>
            <th>peak CPU</th>
            <th>{plain ? "slowed down" : "throttled"}</th>
          </tr>
        </thead>
        <tbody>
          {data.runs.map((r) => (
            <tr key={r.controller} data-controller={r.controller}>
              <td>
                <span className="fan-loop-swatch" style={{ background: COLOR[r.controller] }} />
                {controllerName(r.controller, plain)}
              </td>
              <td className="fan-loop-reversals">{r.reversals}</td>
              <td>{r.fanEnergyKj.toFixed(2)} kJ</td>
              <td>{r.peakCpuC.toFixed(1)} °C</td>
              <td>{r.shutdown ? "shut down" : `${r.throttleS} s`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="fan-loop-prediction">
        {plain
          ? `At the end of the default run the fans are at ${p.fanRpmPct.toFixed(1)}%, where one more point of fan speed cools the processor by ${p.plantGainKPerPct.toFixed(2)} °C. From that the model predicts swings every ${p.periodS?.toFixed(1) ?? "—"} s that take about ${p.envelopeSettleS.toFixed(0)} s to die out, whatever the rule's setting. The run itself swings every ${p.measuredPeriodS?.toFixed(1) ?? "—"} s.`
          : `Integral loop at t+${p.atS}s: ĝ = ${p.plantGainKPerPct.toFixed(3)} K per point at ${p.fanRpmPct.toFixed(1)}%, kp = ${p.kp}, τ = ${p.tauS} s → |λ| = ${p.poleModulus.toFixed(4)} per s (any kp), period ${p.periodS?.toFixed(1) ?? "—"} s, ζ = ${p.dampingRatio.toFixed(3)}, 2% envelope ${p.envelopeSettleS.toFixed(0)} s. Measured period ${p.measuredPeriodS?.toFixed(1) ?? "—"} s. No ringing only below kp·ĝ = ${p.realPoleGainBound.toFixed(4)}.`}
      </div>
      <table className="fan-loop-margins">
        <thead>
          <tr>
            <th>{plain ? "rule" : "controller"}</th>
            <th>lags</th>
            <th>{plain ? "safety margin" : "phase margin"}</th>
            <th>{plain ? "settles?" : "stable"}</th>
          </tr>
        </thead>
        <tbody>
          {p.margins.map((m) => (
            <tr key={`${m.controller}-${m.lags}`} data-stable={m.stable ? "true" : "false"}>
              <td>{controllerName(m.controller, plain)}</td>
              <td>{m.lags}</td>
              <td>{m.phaseMarginDeg.toFixed(1)}°</td>
              <td>{m.stable ? "yes" : "no"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div>{data.note}</div>
    </div>
  );
}
