// "Why this pair": five builds, each as processor + cards + everything else
// on one watt axis against the supply it is drawn on. Every number is a
// WhyRow field; the geometry is src/paper.ts.
import type { WhyRow } from "../types";
import { scale, verdict, wattBar } from "../paper";
import { PART_COLOURS } from "./PaperSum";

// The sidebar panel's own inner width, so 10 units of type is 10 px.
const W = 214;
const PAD = 4;
const ROW_H = 31;
const GROUP_H = 20;
const BAR_H = 12;
const n = (v: number) => v.toLocaleString("en-US");

const KEY = [
  { key: "cpu", label: "processor (Dell)" },
  { key: "gpu", label: "cards (Dell, NVIDIA)" },
  { key: "rest", label: "everything else (estimate)" },
] as const;

export function WhyBars({ rows }: { rows: WhyRow[] }) {
  const groups: WhyRow[][] = [];
  for (const r of rows) {
    const last = groups[groups.length - 1];
    if (last && last[0].supplyWatts === r.supplyWatts) last.push(r);
    else groups.push([r]);
  }
  let y = 0;
  const drawn = groups.map((g) => {
    const top = y;
    y += GROUP_H + g.length * ROW_H;
    return { g, top };
  });
  const axisY = y + 4;
  const x = scale(W, PAD);

  return (
    <>
      {/* The table below carries the same rows for a screen reader. */}
      <svg className="fit-bars" viewBox={`0 0 ${W} ${axisY + 18}`} width="100%" aria-hidden="true">
        <defs>
          <pattern id="why-over" width={4} height={4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width={4} height={4} className="fit-over-ground" />
            <rect width={1.8} height={4} className="fit-over-line" />
          </pattern>
        </defs>
        {drawn.map(({ g, top }) => (
          <g key={g[0].supplyWatts}>
            <text x={PAD} y={top + 13} fontSize={11} fontWeight={600} className="fit-text">
              {n(g[0].supplyWatts)} W supply
            </text>
            {g.map((r, i) => {
              const rowY = top + GROUP_H + i * ROW_H;
              const barY = rowY + 13;
              const bar = wattBar({ cpu: r.cpuWatts, gpu: r.gpuWatts, rest: r.restWatts }, r.supplyWatts, W, PAD);
              const words = verdict(r.totalWatts, r.supplyWatts);
              return (
                <g key={r.id} className="fit-bar" data-build={r.id}>
                  <text x={PAD} y={rowY + 9} fontSize={10} fontWeight={r.fitted ? 700 : 400} className="fit-text">
                    {r.label}: {n(r.totalWatts)} W
                  </text>
                  <text x={W - PAD} y={rowY + 9} fontSize={10} textAnchor="end" fontWeight={r.fitted ? 700 : 400} className={r.fits ? "fit-text" : "fit-over-text"}>
                    {words}
                  </text>
                  {bar.segments.map((s) => (
                    <rect key={s.key} data-part={s.key} x={s.x} y={barY} width={s.width} height={BAR_H} fill={PART_COLOURS[s.key]} />
                  ))}
                  {bar.spare && (
                    <rect className="fit-spare" x={bar.spare.x} y={barY + 0.5} width={bar.spare.width} height={BAR_H - 1} />
                  )}
                  {bar.over && (
                    <rect className="fit-over" x={bar.over.x} y={barY} width={bar.over.width} height={BAR_H} fill="url(#why-over)" />
                  )}
                  <line className="fit-limit" x1={bar.limitX} x2={bar.limitX} y1={barY - 2} y2={barY + BAR_H + 2} />
                </g>
              );
            })}
          </g>
        ))}
        {[0, 500, 1000, 1500].map((t) => (
          <g key={t}>
            <line className="fit-tick" x1={x(t)} x2={x(t)} y1={axisY} y2={axisY + 4} />
            <text x={x(t)} y={axisY + 14} fontSize={10} textAnchor={t === 0 ? "start" : "middle"} className="fit-text">
              {n(t)} W
            </text>
          </g>
        ))}
      </svg>
      <ul className="fit-key" aria-hidden="true">
        {KEY.map((p) => (
          <li key={p.key}>
            <span style={{ background: PART_COLOURS[p.key] }} />
            {p.label}
          </li>
        ))}
        <li>
          <span className="fit-key-over" />
          past the rating
        </li>
      </ul>
    </>
  );
}
