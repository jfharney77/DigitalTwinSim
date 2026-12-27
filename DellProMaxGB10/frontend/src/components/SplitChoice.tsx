import { useEffect, useState } from "react";
import { fetchSplit } from "../api";
import { useLevel } from "../level";
import type { SplitChoiceResponse } from "../types";

// DCI-145: split by tensor or by layer. Every number is read from
// GET /api/split; the chart is the tensor split's rate against the cost of
// one crossing, with the layer split's rate and the break-even marked.
const W = 280;
const H = 150;
const PAD = { l: 34, r: 8, t: 10, b: 28 };

function SweepChart({ data }: { data: SplitChoiceResponse }) {
  const xs = data.sweep.map((p) => p.crossingUs);
  const maxX = Math.max(...xs);
  const maxY = Math.ceil(Math.max(...data.sweep.map((p) => p.tensorTokensPerSecond)) / 5) * 5;
  const x = (us: number) => PAD.l + (us / maxX) * (W - PAD.l - PAD.r);
  const y = (tps: number) => H - PAD.b - (tps / maxY) * (H - PAD.t - PAD.b);
  const path = data.sweep
    .map((p, i) => `${i === 0 ? "M" : "L"}${x(p.crossingUs).toFixed(1)},${y(p.tensorTokensPerSecond).toFixed(1)}`)
    .join(" ");
  const ly = y(data.layerTokensPerSecond);
  const bx = x(data.breakEvenUs);
  return (
    <svg
      className="split-chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`Tensor split tokens per second against microseconds per crossing; it falls below the layer split's ${data.layerTokensPerSecond} at about ${data.breakEvenUs} microseconds`}
    >
      <line x1={PAD.l} y1={H - PAD.b} x2={W - PAD.r} y2={H - PAD.b} stroke="var(--dell-border, #ccc)" />
      <line x1={PAD.l} y1={PAD.t} x2={PAD.l} y2={H - PAD.b} stroke="var(--dell-border, #ccc)" />
      <line x1={PAD.l} y1={ly} x2={W - PAD.r} y2={ly} stroke="var(--dell-muted, #555)" strokeDasharray="4 3" />
      <text x={W - PAD.r} y={ly - 4} textAnchor="end" fill="var(--dell-muted, #555)" fontSize="9">
        layer split {data.layerTokensPerSecond}
      </text>
      <line x1={bx} y1={PAD.t} x2={bx} y2={H - PAD.b} stroke="var(--dell-blue, #0063b8)" strokeDasharray="2 3" />
      <text x={bx + 3} y={PAD.t + 8} fill="var(--dell-blue, #0063b8)" fontSize="9">
        break-even ≈ {Math.round(data.breakEvenUs)} µs
      </text>
      <path d={path} fill="none" stroke="var(--dell-text, #222)" strokeWidth={2} />
      <text x={PAD.l - 4} y={y(maxY) + 3} textAnchor="end" fill="var(--dell-muted, #555)" fontSize="9">
        {maxY}
      </text>
      <text x={PAD.l - 4} y={H - PAD.b + 3} textAnchor="end" fill="var(--dell-muted, #555)" fontSize="9">
        0
      </text>
      <text x={PAD.l} y={H - PAD.b + 12} textAnchor="middle" fill="var(--dell-muted, #555)" fontSize="9">
        0
      </text>
      <text x={W - PAD.r} y={H - PAD.b + 12} textAnchor="end" fill="var(--dell-muted, #555)" fontSize="9">
        {maxX} µs
      </text>
      <text x={(W + PAD.l) / 2} y={H - 4} textAnchor="middle" fill="var(--dell-muted, #555)" fontSize="9">
        cost of one crossing (tensor split, tokens/s)
      </text>
    </svg>
  );
}

export function SplitChoice() {
  const level = useLevel();
  const [data, setData] = useState<SplitChoiceResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchSplit()
      .then(setData)
      .catch((e) => setError(String(e)));
  }, [level]);
  if (error) return <div className="an-panel mini">Split comparison unavailable: {error}</div>;
  if (!data) return null;
  return (
    <div className="an-panel split-choice">
      <h2>{data.title}</h2>
      {data.rows.map((r) => (
        <div className="stat" key={r.id}>
          <span>{r.label}</span>
          <span>
            {r.streams > 1
              ? `${r.aggregateTokensPerSecond} tok/s total, ${r.tokensPerSecond} each`
              : `${r.tokensPerSecond} tok/s`}
            {` · ${r.crossingsPerToken} crossings`}
          </span>
        </div>
      ))}
      <SweepChart data={data} />
      <p className="mini">{data.summary}</p>
    </div>
  );
}
