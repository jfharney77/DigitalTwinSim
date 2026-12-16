// The fit matrix as bars (DCI-271): each build's peak as processor + card +
// everything else on one watt axis, against its supply's rating line. Every
// number is a FitRow field; nothing here adds or subtracts watts.
import { FAMILY_COLOURS } from "@twinsim/twin-ui";
import type { FitRow } from "../types";

// The sidebar panel's own inner width, so 10 units of type is 10 px.
const W = 214;
const AXIS_MAX = 1600;
const ROW_H = 31;
const GROUP_H = 20;
const BAR_H = 12;
const X0 = 4;
const x = (watts: number) => X0 + (watts / AXIS_MAX) * (W - 2 * X0);
const n = (v: number) => v.toLocaleString("en-US");

// The processor and the card are one family on the map (compute), so the bars
// use two weights of that family's blue to keep them apart.
const PARTS = [
  { key: "cpu", label: "processor", colour: FAMILY_COLOURS.compute.stroke },
  { key: "gpu", label: "graphics card", colour: FAMILY_COLOURS.compute.base },
  { key: "rest", label: "everything else", colour: FAMILY_COLOURS.other.stroke },
] as const;

const shortName = (r: FitRow) =>
  `${r.cpuName} + ${r.gpuName.replace(/ Blackwell.*$/, "")}`;

export function FitBars({ rows }: { rows: FitRow[] }) {
  const groups: FitRow[][] = [];
  for (const r of rows) {
    const last = groups[groups.length - 1];
    if (last && last[0].psuId === r.psuId) last.push(r);
    else groups.push([r]);
  }
  let y = 0;
  const drawn = groups.map((g) => {
    const top = y;
    y += GROUP_H + g.length * ROW_H;
    return { g, top };
  });
  const axisY = y + 4;

  return (
    <>
      {/* The table below carries the same rows for a screen reader. */}
      <svg className="fit-bars" viewBox={`0 0 ${W} ${axisY + 18}`} width="100%" aria-hidden="true">
        <defs>
          <pattern id="fit-over" width={4} height={4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width={4} height={4} className="fit-over-ground" />
            <rect width={1.8} height={4} className="fit-over-line" />
          </pattern>
        </defs>
        {drawn.map(({ g, top }) => (
          <g key={g[0].psuId}>
            <text x={X0} y={top + 13} fontSize={11} fontWeight={600} className="fit-text">
              {n(g[0].psuRatingWatts)} W supply
            </text>
            {g.map((r, i) => {
              const rowY = top + GROUP_H + i * ROW_H;
              const barY = rowY + 13;
              const limit = x(r.psuRatingWatts);
              const peak = x(r.peakDcWatts);
              const watts = { cpu: r.cpuPeakWatts, gpu: r.gpuPeakWatts, rest: r.restWatts };
              let sum = 0;
              // Words go right of the bar and the line, or inside the spare
              // gap when the line is near the right edge.
              const inGap = limit > W - 70;
              return (
                <g key={`${r.cpuId}-${r.gpuId}`} className="fit-bar" data-build={`${r.psuId}/${r.cpuId}/${r.gpuId}`}>
                  <text x={X0} y={rowY + 9} fontSize={10} fontWeight={r.fitted ? 700 : 400} className="fit-text">
                    {shortName(r)}
                  </text>
                  <text x={W - X0} y={rowY + 9} fontSize={10} textAnchor="end" fontWeight={r.fitted ? 700 : 400} className="fit-text">
                    {n(r.peakDcWatts)} W
                  </text>
                  {PARTS.map((p) => {
                    const from = sum;
                    sum += watts[p.key];
                    return (
                      <rect
                        key={p.key}
                        data-part={p.key}
                        x={x(from)}
                        y={barY}
                        width={x(sum) - x(from)}
                        height={BAR_H}
                        fill={p.colour}
                      />
                    );
                  })}
                  {r.fits ? (
                    <rect className="fit-spare" x={peak} y={barY + 0.5} width={limit - peak} height={BAR_H - 1} />
                  ) : (
                    <rect className="fit-over" x={limit} y={barY} width={peak - limit} height={BAR_H} fill="url(#fit-over)" />
                  )}
                  <line className="fit-limit" x1={limit} x2={limit} y1={barY - 2} y2={barY + BAR_H + 2} />
                  <text
                    x={(inGap ? peak : Math.max(peak, limit)) + 5}
                    y={barY + 9}
                    fontSize={10}
                    className={r.fits ? "fit-text" : "fit-over-text"}
                  >
                    {r.fits ? `${n(r.headroomWatts)} W spare` : `${n(r.overBudgetWatts)} W over`}
                  </text>
                </g>
              );
            })}
          </g>
        ))}
        {[0, 250, 500, 750, 1000, 1250, 1500].map((t) => (
          <g key={t}>
            <line className="fit-tick" x1={x(t)} x2={x(t)} y1={axisY} y2={axisY + 4} />
            {t % 500 === 0 && (
              <text x={t === 1500 ? W - X0 + 2 : x(t)} y={axisY + 14} fontSize={10} textAnchor={t === 0 ? "start" : t === 1500 ? "end" : "middle"} className="fit-text">
                {n(t)} W
              </text>
            )}
          </g>
        ))}
      </svg>
      <ul className="fit-key" aria-hidden="true">
        {PARTS.map((p) => (
          <li key={p.key}>
            <span style={{ background: p.colour }} />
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
