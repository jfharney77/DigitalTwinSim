import type { MouseEvent } from "react";
import {
  LICENCE_MAX,
  bestAt,
  costAt,
  costRange,
  curveSummary,
  envelopeSegments,
  licenceAtFrac,
  roundLicence,
  samples,
  usd,
  xFrac,
  yFrac,
} from "../licenceCurve";
import type { Cross, Line } from "../licenceCurve";

// Cost per unit of work against the licence: one thin line per processor,
// the lower envelope drawn bold, and a marker at the reader's licence. Both
// axes are logarithmic (the licence axis is linear near zero so $0 has a
// place). The slider beside the chart is the keyboard control; a click on
// the chart sets the licence too.

const W = 100;
const H = 60;
const LEFT = 12;
const RIGHT = 3;
const TOP = 8;
const BOTTOM = 9;
const X_TICKS = [0, 10, 100, 1000, 10000];

const px = (licence: number) => LEFT + xFrac(licence) * (W - LEFT - RIGHT);

export function LicenceCurve({
  lines,
  crossovers,
  licence,
  unit,
  estimate,
  onLicence,
}: {
  lines: Line[];
  crossovers: Cross[];
  licence: number;
  unit: string;
  estimate: boolean;
  onLicence: (licence: number) => void;
}) {
  const range = costRange(lines);
  const py = (cost: number) => H - BOTTOM - yFrac(cost, range) * (H - TOP - BOTTOM);
  const path = (line: Line, from = 0, to = LICENCE_MAX) =>
    samples(line, from, to)
      .map(([l, c], i) => `${i ? "L" : "M"}${px(l).toFixed(2)} ${py(c).toFixed(2)}`)
      .join(" ");
  const byId = new Map(lines.map((l) => [l.id, l]));
  const segments = envelopeSegments(lines, crossovers);
  const best = bestAt(lines, licence);
  const yTicks: number[] = [];
  for (let t = Math.pow(10, Math.ceil(Math.log10(range[0]))); t <= range[1]; t *= 10) yTicks.push(t);

  const click = (e: MouseEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left) / box.width) * W;
    onLicence(roundLicence(licenceAtFrac((x - LEFT) / (W - LEFT - RIGHT))));
  };
  // Keep the badge inside the plot whichever side the marker is on.
  const markX = px(licence);
  const badgeLeft = markX > (LEFT + W - RIGHT) / 2;

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      className="lc-chart"
      role="img"
      aria-label={curveSummary(lines, crossovers, licence, unit)}
      onClick={click}
    >
      {yTicks.map((t) => (
        <g key={t}>
          <line x1={LEFT} x2={W - RIGHT} y1={py(t)} y2={py(t)} className="lc-grid" />
          <text x={LEFT - 1} y={py(t) + 0.7} textAnchor="end" className="lc-tick">
            {usd(t).replace(/\.00$/, "")}
          </text>
        </g>
      ))}
      {X_TICKS.map((t) => (
        <g key={t}>
          <line x1={px(t)} x2={px(t)} y1={TOP} y2={H - BOTTOM} className="lc-grid" />
          <text x={px(t)} y={H - BOTTOM + 3.2} textAnchor="middle" className="lc-tick">
            {usd(t).replace(/\.00$/, "")}
          </text>
        </g>
      ))}
      <text x={(LEFT + W - RIGHT) / 2} y={H - 1.2} textAnchor="middle" className="lc-axis">
        licence, dollars per core per year
      </text>
      <text x={1} y={3.2} className="lc-axis">
        dollars per {unit} per year{estimate ? " (estimate)" : " (the twin's model)"}
      </text>

      {lines.map((l) => (
        <path key={l.id} d={path(l)} className={l.id === best?.id ? "lc-line lc-line-best" : "lc-line"} />
      ))}
      {segments.map((s) => {
        const l = byId.get(s.id);
        if (!l) return null;
        const mid = licenceAtFrac((xFrac(s.from) + xFrac(s.to)) / 2);
        const wide = xFrac(s.to) - xFrac(s.from) > 0.07;
        return (
          <g key={`${s.id}-${s.from}`}>
            <path d={path(l, s.from, s.to)} className="lc-envelope" />
            {wide && (
              <text x={px(mid)} y={py(costAt(l, mid)) + 4} textAnchor="middle" className="lc-part">
                {s.model.replace("EPYC ", "")}
              </text>
            )}
          </g>
        );
      })}
      {crossovers
        .filter((c) => c.licencePerCoreYear < LICENCE_MAX)
        .map((c) => {
          const l = byId.get(c.toId);
          return l ? (
            <circle
              key={c.toId}
              cx={px(c.licencePerCoreYear)}
              cy={py(costAt(l, c.licencePerCoreYear))}
              r={0.9}
              className="lc-cross"
            />
          ) : null;
        })}

      {best && (
        <g className="lc-marker">
          <line x1={markX} x2={markX} y1={TOP} y2={H - BOTTOM} className="lc-cursor" />
          <circle cx={markX} cy={py(costAt(best, licence))} r={1.2} className="lc-dot" />
          <text
            x={markX + (badgeLeft ? -1.5 : 1.5)}
            y={TOP + 2.4}
            textAnchor={badgeLeft ? "end" : "start"}
            className="lc-badge"
          >
            {best.model} · {best.cores} cores
          </text>
          <text
            x={markX + (badgeLeft ? -1.5 : 1.5)}
            y={TOP + 5.2}
            textAnchor={badgeLeft ? "end" : "start"}
            className="lc-badge-sub"
          >
            {usd(costAt(best, licence))} per {unit}
          </text>
        </g>
      )}
    </svg>
  );
}
