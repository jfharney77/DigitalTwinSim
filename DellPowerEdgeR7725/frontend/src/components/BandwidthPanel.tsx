import type { BandwidthCurve } from "../types";

export type Limit = "latency" | "bandwidth";

const LIMITS: { id: Limit; label: string }[] = [
  { id: "latency", label: "Latency" },
  { id: "bandwidth", label: "Bandwidth" },
];

export function LimitSwitch({ limit, onLimit }: { limit: Limit; onLimit: (l: Limit) => void }) {
  return (
    <div className="scenario-picker limit-switch" role="group" aria-labelledby="limit-label">
      <span id="limit-label">What is the program limited by?</span>
      {LIMITS.map((x) => (
        <button
          key={x.id}
          className={limit === x.id ? "active" : ""}
          aria-pressed={limit === x.id}
          onClick={() => onLimit(x.id)}
        >
          {x.label}
        </button>
      ))}
    </div>
  );
}

// The plot, in viewBox units.
const W = 640;
const H = 300;
const LEFT = 56;
const RIGHT = 24;
const TOP = 34;
const BOTTOM = 42;

const gb = (v: number) => Math.round(v).toLocaleString("en-US");

// Ceiling against CXL traffic share (TI-112). Every number is the backend's.
export function BandwidthPanel({ curve, phase }: { curve: BandwidthCurve; phase: string }) {
  const xMax = curve.samples[curve.samples.length - 1].cxlSharePercent;
  const yMax = Math.ceil(curve.combinedGbps / 500) * 500;
  const x = (share: number) => LEFT + (share / xMax) * (W - LEFT - RIGHT);
  const y = (v: number) => H - BOTTOM - (v / yMax) * (H - TOP - BOTTOM);
  const current = phase === "spill" ? "spill" : phase === "tier" || phase === "steady" ? "tiered" : null;
  const yTicks = Array.from({ length: yMax / 500 + 1 }, (_, i) => i * 500);
  const xTicks = Array.from({ length: Math.floor(xMax / 5) + 1 }, (_, i) => i * 5);
  const summary = curve.markers
    .map((m) => `${m.label}: ${m.cxlSharePercent}% on CXL, ${gb(m.ceilingGbps)} GB/s`)
    .join(". ");

  return (
    <section className="bandwidth-panel" aria-label="Bandwidth ceiling">
      <h2>Bandwidth ceiling against the share of traffic on CXL</h2>
      <svg
        className="bw-chart"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${summary}. DIMMs alone: ${gb(curve.dimmGbps)} GB/s.`}
      >
        {yTicks.map((t) => (
          <text key={t} className="bw-tick" x={LEFT - 8} y={y(t) + 4} textAnchor="end">
            {gb(t)}
          </text>
        ))}
        {xTicks.map((t) => (
          <text key={t} className="bw-tick" x={x(t)} y={H - BOTTOM + 18} textAnchor="middle">
            {t}%
          </text>
        ))}
        <path className="bw-axis" d={`M${LEFT},${TOP} V${H - BOTTOM} H${W - RIGHT}`} />
        <text className="bw-tick" x={4} y={14}>
          GB/s
        </text>
        <text className="bw-tick" x={W - RIGHT} y={H - 6} textAnchor="end">
          share of traffic on CXL
        </text>
        <path className="bw-dimms" d={`M${LEFT},${y(curve.dimmGbps)} H${W - RIGHT}`} />
        <text className="bw-tick" x={W - RIGHT} y={y(curve.dimmGbps) - 6} textAnchor="end">
          DIMMs alone {gb(curve.dimmGbps)}
        </text>
        <polyline
          className="bw-line"
          points={curve.samples.map((p) => `${x(p.cxlSharePercent)},${y(p.ceilingGbps)}`).join(" ")}
        />
        {curve.markers.map((m) => {
          const cx = x(m.cxlSharePercent);
          const cy = y(m.ceilingGbps);
          // The two left-hand points sit close together: one label goes
          // below the line, the others above or beside their dots.
          const at =
            m.id === "tiered"
              ? { x: cx, y: cy + 22, anchor: "start" as const }
              : m.id === "peak"
                ? { x: cx, y: cy - 14, anchor: "middle" as const }
                : { x: cx + 12, y: cy - 4, anchor: "start" as const };
          return (
            <g key={m.id}>
              {current === m.id && <circle className="bw-current" cx={cx} cy={cy} r={10} />}
              <circle className={`bw-dot bw-${m.id}`} cx={cx} cy={cy} r={5} />
              <text className="bw-label" x={at.x} y={at.y} textAnchor={at.anchor}>
                {m.label}: {gb(m.ceilingGbps)}
              </text>
            </g>
          );
        })}
      </svg>
      <table className="bw-table">
        <thead>
          <tr>
            <th scope="col">Placement</th>
            <th scope="col">Traffic on CXL</th>
            <th scope="col">Ceiling</th>
            <th scope="col">Mean latency</th>
            <th scope="col">Filled first</th>
          </tr>
        </thead>
        <tbody>
          {curve.markers.map((m) => (
            <tr key={m.id} aria-current={current === m.id ? "step" : undefined}>
              <th scope="row">{m.label}</th>
              <td>{m.cxlSharePercent}%</td>
              <td>{gb(m.ceilingGbps)} GB/s</td>
              <td>{m.meanAccessNs} ns</td>
              <td>{m.limitedBy === "dimms" ? "DIMMs" : m.limitedBy === "cards" ? "CXL links" : "both together"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>{curve.shapeNote}</p>
      <p>{curve.latencyNote}</p>
      <p>{curve.policyNote}</p>
      <p>{curve.scanNote}</p>
      <p>{curve.assumptionNote}</p>
      <p className="mini">
        {curve.sources.map((s) => (
          <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
            {s.label}
          </a>
        ))}
      </p>
    </section>
  );
}
