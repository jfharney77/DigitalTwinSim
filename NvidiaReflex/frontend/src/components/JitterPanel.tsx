import { useState } from "react";
import type { JitterPoint, JitterStudy } from "../types";

// The margin study (DCI-180): two small charts, one axis each, with a slider
// that picks a margin. Every number is from the backend.

const W = 100;
const H = 56;
const LEFT = 9;
const RIGHT = 2;
const TOP = 3;
const BOTTOM = 11;

interface Series {
  name: string;
  values: number[];
  className: string;
}

function Chart({
  title,
  unit,
  points,
  series,
  cursor,
  reference,
  top,
  ticks,
}: {
  title: string;
  unit: string;
  points: JitterPoint[];
  series: Series[];
  cursor: number;
  reference?: { value: number; label: string };
  top: number;
  ticks: number[];
}) {
  const maxMargin = points[points.length - 1].marginMs;
  const x = (m: number) => LEFT + (m / maxMargin) * (W - LEFT - RIGHT);
  const y = (v: number) => TOP + (1 - v / top) * (H - TOP - BOTTOM);
  const chosen = points[cursor].marginMs;
  return (
    <figure className="jitter-chart">
      <h3>{title}</h3>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title} against the safety margin`}>
        {ticks.map((t) => (
          <g key={t}>
            <line className="jc-grid" x1={LEFT} x2={W - RIGHT} y1={y(t)} y2={y(t)} />
            <text className="jc-text" x={LEFT - 1.2} y={y(t) + 1} textAnchor="end">
              {t}
              {unit}
            </text>
          </g>
        ))}
        {[0, 1, 2, 3, 4].map((m) => (
          <text key={m} className="jc-text" x={x(m)} y={H - 6} textAnchor="middle">
            {m}
          </text>
        ))}
        <text className="jc-text" x={(LEFT + W - RIGHT) / 2} y={H - 1.5} textAnchor="middle">
          safety margin, ms
        </text>
        {reference && (
          <>
            <line className="jc-ref" x1={LEFT} x2={W - RIGHT} y1={y(reference.value)} y2={y(reference.value)} />
            <text className="jc-text" x={W - RIGHT} y={y(reference.value) - 1.2} textAnchor="end">
              {reference.label}
            </text>
          </>
        )}
        <line className="jc-cursor" x1={x(chosen)} x2={x(chosen)} y1={TOP} y2={H - BOTTOM} />
        {series.map((s) => (
          <g key={s.name}>
            <polyline
              className={s.className}
              points={s.values.map((v, i) => `${x(points[i].marginMs)},${y(v)}`).join(" ")}
            />
            <circle className="jc-dot" cx={x(chosen)} cy={y(s.values[cursor])} r={1} />
          </g>
        ))}
      </svg>
      <figcaption className="jc-legend">
        {series.map((s) => (
          <span key={s.name}>
            <svg viewBox="0 0 10 2" aria-hidden="true">
              <line className={s.className} x1="0" x2="10" y1="1" y2="1" />
            </svg>
            {s.name}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}

export function JitterPanel({ study }: { study: JitterStudy }) {
  const { points } = study;
  // Open on the slider stop nearest the margin the rule picks.
  const nearest = points.reduce(
    (best, p, i) =>
      Math.abs(p.marginMs - study.best.marginMs) < Math.abs(points[best].marginMs - study.best.marginMs) ? i : best,
    0,
  );
  const [cursor, setCursor] = useState(nearest);
  const p = points[cursor];
  const step = points[1].marginMs - points[0].marginMs;
  return (
    <section className="jitter-panel" aria-label="Frame times that wobble">
      <p>{study.summary}</p>
      <label className="field">
        Safety margin: {p.marginMs.toFixed(2)} ms
        <input
          type="range"
          min={0}
          max={points[points.length - 1].marginMs}
          step={step}
          value={p.marginMs}
          onChange={(e) => setCursor(Math.round(Number(e.target.value) / step))}
        />
      </label>
      <div className="jitter-readout">
        <div className="stat">
          <span>mean, input sample to render end</span>
          <span>{p.meanLatencyMs.toFixed(2)} ms</span>
        </div>
        <div className="stat">
          <span>99th percentile</span>
          <span>{p.p99LatencyMs.toFixed(2)} ms</span>
        </div>
        <div className="stat">
          <span>GPU idle, simulated</span>
          <span>{p.gpuIdlePct.toFixed(2)}%</span>
        </div>
        <div className="stat">
          <span>GPU idle, closed form</span>
          <span>{p.closedFormIdlePct.toFixed(2)}%</span>
        </div>
        <div className="stat">
          <span>frames that find the GPU waiting</span>
          <span>{p.idleFramePct.toFixed(1)}%</span>
        </div>
      </div>
      <div className="jitter-charts">
        <Chart
          title="Latency"
          unit=""
          points={points}
          cursor={cursor}
          top={35}
          ticks={[0, 10, 20, 30]}
          reference={{ value: study.offLatencyMs, label: `Reflex off, exact times: ${study.offLatencyMs} ms` }}
          series={[
            { name: "mean, ms", values: points.map((q) => q.meanLatencyMs), className: "jc-line" },
            { name: "99th percentile, ms", values: points.map((q) => q.p99LatencyMs), className: "jc-line jc-dashed" },
          ]}
        />
        <Chart
          title="GPU time lost"
          unit="%"
          points={points}
          cursor={cursor}
          top={8}
          ticks={[0, 2, 4, 6, 8]}
          series={[
            { name: "simulated", values: points.map((q) => q.gpuIdlePct), className: "jc-line" },
            { name: "closed form", values: points.map((q) => q.closedFormIdlePct), className: "jc-second" },
          ]}
        />
      </div>
      <table className="contract-table">
        <thead>
          <tr>
            <th>Frames allowed to find the GPU waiting</th>
            <th>Margin needed</th>
          </tr>
        </thead>
        <tbody>
          {study.quantiles.map((q) => (
            <tr key={q.idleFramePct}>
              <td>{q.idleFramePct}%</td>
              <td>{q.marginMs.toFixed(2)} ms</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Jitter: CPU {study.sigmaCpuMs} ms and GPU {study.sigmaGpuMs} ms
        standard deviation, {study.sigmaMs.toFixed(2)} ms combined
        (illustrative). Latency weight: {study.latencyWeight}, so the rule
        picks {study.best.marginMs.toFixed(2)} ms (illustrative). Predictor:{" "}
        {study.predictor}. {study.frames.toLocaleString("en-US")} frames, seed{" "}
        {study.seed}.
      </p>
      <p className="mini">{study.modelNote}</p>
    </section>
  );
}
