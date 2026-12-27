import type { CompactionResponse } from "../types";

// DCI-185: small files between rewrites of the Iceberg table. Every number is
// the backend's /api/compaction answer; this draws it and moves the inputs.

export interface CompactionInputs {
  filesPerH: number;
  hotShare: number;
  compactionCostS: number;
  intervalH: number | null; // null: use the optimum
}

const W = 320;
const H = 130;
const PAD = { left: 40, right: 8, top: 10, bottom: 22 };
const n = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 0 });
const hours = (h: number) => (h < 1 ? `${Math.round(h * 60)} min` : `${Number(h.toFixed(2))} h`);

function frame(xMax: number, yMax: number) {
  return {
    x: (v: number) => PAD.left + (v / xMax) * (W - PAD.left - PAD.right),
    y: (v: number) => H - PAD.bottom - (v / yMax) * (H - PAD.top - PAD.bottom),
  };
}

function Axes({ yMax, xMax, x, y }: { yMax: number; xMax: number; x: (v: number) => number; y: (v: number) => number }) {
  return (
    <g className="sf-axes">
      <line x1={PAD.left} y1={y(0)} x2={W - PAD.right} y2={y(0)} />
      <line x1={PAD.left} y1={y(0)} x2={PAD.left} y2={PAD.top} />
      <text x={PAD.left - 4} y={y(yMax) + 4} textAnchor="end">{n(yMax)}</text>
      <text x={PAD.left - 4} y={y(0)} textAnchor="end">0</text>
      <text x={PAD.left} y={H - 8}>0</text>
      <text x={x(xMax)} y={H - 8} textAnchor="end">{xMax} h</text>
    </g>
  );
}

function Sawtooth({ data }: { data: CompactionResponse }) {
  const xMax = (data.sawtooth.length - 1) * data.sawtoothStepMin / 60;
  const yMax = Math.max(data.peakFiles, 1);
  const { x, y } = frame(xMax, yMax);
  // The exact teeth: up to the peak at each rewrite, then down to zero.
  let d = `M ${x(0)} ${y(0)}`;
  for (let k = 1; (k - 1) * data.intervalH < xMax; k++) {
    const end = Math.min(k * data.intervalH, xMax);
    d += ` L ${x(end)} ${y((end - (k - 1) * data.intervalH) * data.filesPerH)}`;
    if (end < xMax) d += ` L ${x(end)} ${y(0)}`;
  }
  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Small files over ${xMax} hours, rising to ${data.peakFiles} before each rewrite`}>
        <Axes xMax={xMax} yMax={yMax} x={x} y={y} />
        <path className="sf-line" d={d} />
      </svg>
      <figcaption>Small files in the newest partition</figcaption>
    </figure>
  );
}

function CostCurve({ data }: { data: CompactionResponse }) {
  const xMax = 6;
  const yMax = Math.ceil(data.optimumCostPerHourS * 3 / 100) * 100;
  const { x, y } = frame(xMax, yMax);
  const points = data.curve.filter((p) => p.costPerHourS <= yMax).map((p) => `${x(p.intervalH)},${y(p.costPerHourS)}`);
  const mark = (h: number, cls: string, label: string, row: number) =>
    h <= xMax ? (
      <g className={cls}>
        <line x1={x(h)} y1={y(0)} x2={x(h)} y2={PAD.top} />
        <text x={x(h) + 3} y={PAD.top + 8 + row * 11}>{label}</text>
      </g>
    ) : null;
  return (
    <figure>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Worker-seconds per hour against the rewrite interval, lowest at ${hours(data.optimumH)}`}>
        <Axes xMax={xMax} yMax={yMax} x={x} y={y} />
        <polyline className="sf-line" points={points.join(" ")} />
        {mark(data.optimumH, "sf-best", `lowest cost ${hours(data.optimumH)}`, 0)}
        {mark(data.latencyCapH, "sf-cap", `wait limit ${hours(data.latencyCapH)}`, 1)}
      </svg>
      <figcaption>Worker-seconds per hour, by rewrite interval</figcaption>
    </figure>
  );
}

export function CompactionPanel({
  data,
  inputs,
  onInputs,
}: {
  data: CompactionResponse;
  inputs: CompactionInputs;
  onInputs: (next: CompactionInputs) => void;
}) {
  const slider = (label: string, value: number, min: number, max: number, step: number, shown: string, set: (v: number) => void) => (
    <label>
      {label}{" "}
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => set(Number(e.target.value))} aria-valuetext={shown} />{" "}
      <span>{shown}</span>
    </label>
  );
  return (
    <section className="sf-panel">
      <h3>Small files: when to rewrite the Iceberg table</h3>
      <p className="sf-lead">
        {`Lowest cost: rewrite every ${hours(data.optimumH)}, ${n(data.optimumCostPerHourS)} worker-seconds an hour. ` +
          `To keep the extra wait under ${data.maxExtraS} s on average, rewrite at least every ${hours(data.latencyCapH)}.`}
      </p>
      <p className="sf-lead sf-chosen">
        {`At ${hours(data.intervalH)}: ${n(data.costPerHourS)} worker-seconds an hour, ` +
          `${n(data.peakFiles)} files before each rewrite, ${data.meanExtraS} s extra per query that reads them` +
          (data.withinCap ? "." : ", over the wait limit.")}
      </p>
      <div className="sf-inputs">
        {slider("Files written per hour", inputs.filesPerH, 30, 960, 30, n(data.filesPerH), (v) => onInputs({ ...inputs, filesPerH: v }))}
        {slider("Queries that read the new files", inputs.hotShare, 0.05, 1, 0.05, `${Math.round(data.hotShare * 100)}%`, (v) => onInputs({ ...inputs, hotShare: v }))}
        {slider("Cost of one rewrite, worker-seconds", inputs.compactionCostS, 100, 3000, 100, n(data.compactionCostS), (v) => onInputs({ ...inputs, compactionCostS: v }))}
        {slider("Rewrite every, hours", inputs.intervalH ?? data.intervalH, 0.25, 6, 0.25, hours(data.intervalH), (v) => onInputs({ ...inputs, intervalH: v }))}
        {inputs.intervalH !== null && (
          <button onClick={() => onInputs({ ...inputs, intervalH: null })}>Use the lowest-cost interval</button>
        )}
      </div>
      <div className="sf-charts">
        <Sawtooth data={data} />
        <CostCurve data={data} />
      </div>
      <table className="sf-table">
        <thead>
          <tr>
            <th>Rewrite every</th>
            <th>Cost per hour, worker-s</th>
            <th>Files at peak</th>
            <th>Mean extra per query</th>
          </tr>
        </thead>
        <tbody>
          {data.rows.map((r) => (
            <tr key={`${r.intervalH}-${r.isOptimum}`} className={r.isOptimum ? "sf-own" : undefined}>
              <td>{hours(r.intervalH)}{r.isOptimum ? " (lowest)" : ""}</td>
              <td>{n(r.costPerHourS)}</td>
              <td>{n(r.peakFiles)}</td>
              <td>{r.meanExtraS} s</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{data.note}</p>
      <p className="mini">
        {data.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}
