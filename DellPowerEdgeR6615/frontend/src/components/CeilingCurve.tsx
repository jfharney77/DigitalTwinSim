import { hostedHref } from "@twinsim/twin-ui";
import type { Contrast } from "../types";
import { capacityRange, capacityText, capacityTicks, curveSummary, waysTo, xFrac, yFrac } from "../ceilingCurve";

// Bandwidth ceiling against capacity for every full board. This server's line
// is flat; its successor has two, because it has two slots on each channel.
// The marker follows the board the page is showing.

const W = 100;
const H = 46;
const LEFT = 9;
const RIGHT = 5;
const TOP = 8;
const BOTTOM = 8;
const Y: [number, number] = [350, 525];
const Y_TICKS = [350, 400, 450, 500];
const COMPARE_GB = 1536;

export function CeilingCurve({ contrast, capacityGb, full }: { contrast: Contrast; capacityGb: number; full: boolean }) {
  const range = capacityRange(contrast.lines);
  const px = (gb: number) => LEFT + xFrac(gb, range) * (W - LEFT - RIGHT);
  const py = (gbs: number) => H - BOTTOM - yFrac(gbs, Y) * (H - TOP - BOTTOM);
  const own = contrast.lines[0];
  const here = full ? own.points.find((p) => p.capacityGb === capacityGb) : undefined;
  return (
    <section className="an-card curve-card">
      <h3 className="curve-title">Bigger modules move right and never up</h3>
      <div className="cc-scroll">
      <svg viewBox={`0 0 ${W} ${H}`} className="cc-chart" role="img" aria-label={curveSummary(contrast)}>
        {Y_TICKS.map((t) => (
          <g key={t}>
            <line x1={LEFT} x2={W - RIGHT} y1={py(t)} y2={py(t)} className="cc-grid" />
            <text x={LEFT - 1} y={py(t) + 0.6} textAnchor="end" className="cc-tick">
              {t}
            </text>
          </g>
        ))}
        {capacityTicks(range).map((t) => (
          <text key={t} x={px(t)} y={H - BOTTOM + 3} textAnchor="middle" className="cc-tick">
            {capacityText(t)}
          </text>
        ))}
        <text x={1} y={3} className="cc-axis">
          GB/s at most, axis starts at 350
        </text>
        <text x={W - RIGHT} y={H - 1.2} textAnchor="end" className="cc-axis">
          capacity of a full board
        </text>
        {contrast.lines.map((l) => {
          const pts = l.points.map((p) => [px(p.capacityGb), py(p.ceilingGbs)] as const);
          const last = l.points[l.points.length - 1];
          // Each name sits beside its line, clear of the points and the grid.
          return (
            <g key={l.id} className={`cc-line cc-${l.id}`}>
              <path d={pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)} ${y.toFixed(2)}`).join(" ")} />
              {pts.map(([x, y], i) => (
                <circle key={i} cx={x} cy={y} r={0.55} />
              ))}
              <text
                x={l.id === "r6715-two" ? px(last.capacityGb) : px(range[0])}
                y={l.id === "r6715-two" ? py(last.ceilingGbs) + 2.8 : py(l.points[0].ceilingGbs) - 1.6}
                textAnchor={l.id === "r6715-two" ? "end" : "start"}
              >
                {l.machine.replace("PowerEdge ", "")}, {l.how}
              </text>
            </g>
          );
        })}
        {here && (
          <g className="cc-here">
            <circle cx={px(here.capacityGb)} cy={py(here.ceilingGbs)} r={1.3} />
            <text x={px(here.capacityGb)} y={py(here.ceilingGbs) + 3.4} textAnchor="middle">
              this step: {capacityText(here.capacityGb)}
            </text>
          </g>
        )}
      </svg>
      </div>
      <table className="curve-table">
        <caption>Three ways to 1,536 GB</caption>
        <thead>
          <tr>
            <th scope="col">Server</th>
            <th scope="col">Modules</th>
            <th scope="col">Runs at</th>
            <th scope="col">Ceiling</th>
          </tr>
        </thead>
        <tbody>
          {waysTo(COMPARE_GB, contrast.lines).map(({ line, point }) => (
            <tr key={line.id}>
              <th scope="row">
                {line.twinPort ? (
                  <a href={hostedHref(line.twinDirectory, line.twinPort)}>
                    {line.machine}
                  </a>
                ) : (
                  line.machine
                )}
              </th>
              <td>
                {point.dimms} x {point.dimmGb} GB
              </td>
              <td>{point.mts.toLocaleString("en-US")} MT/s</td>
              <td>{point.ceilingGbs.toFixed(1)} GB/s</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{contrast.note}</p>
    </section>
  );
}
