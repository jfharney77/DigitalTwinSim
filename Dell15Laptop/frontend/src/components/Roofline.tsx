import type { ChannelState, Roofline as RooflineData } from "../types";
import { attainable, domainOf, place, polyline } from "../roofline";

// Both rooflines on log-log axes, with the pass on the layout the current
// step has installed. Every number is the backend's; this draws them.

const W = 320;
const H = 170;
const FRAME = { x: 44, y: 12, w: 262, h: 124 };
const LEGEND_X = FRAME.x + FRAME.w - 72;

export function Roofline({ data, state }: { data: RooflineData; state: ChannelState | null }) {
  if (data.points.length === 0) return null;
  const domain = domainOf(data.points, data.peakGflops);
  const at = (x: number, y: number) => place(x, y, domain, FRAME);
  const one = polyline(data.points.map((p) => at(p.flopPerByte, p.oneChannelGflops)));
  const two = polyline(data.points.map((p) => at(p.flopPerByte, p.twoChannelGflops)));
  const dual = (state?.channels ?? 1) >= 2;
  const w = data.workloadFlopPerByte;
  const here = state
    ? at(w, attainable(w, state.peakGflops, state.peakGbps))
    : null;
  const ridgeOne = at(data.ridgeOne, data.peakGflops);
  const ridgeTwo = at(data.ridgeTwo, data.peakGflops);
  const bottom = FRAME.y + FRAME.h;
  const fmt = (n: number) => (Number.isInteger(n) ? `${n}` : n.toFixed(1));
  const summary =
    `Roofline. One channel reaches the graphics' ceiling of ${fmt(data.peakGflops)} GFLOP/s at ` +
    `${fmt(data.ridgeOne)} operations a byte, two channels at ${fmt(data.ridgeTwo)}. ` +
    (state
      ? `The pass at ${fmt(w)} operations a byte gets ${fmt(state.attainableGflops)} GFLOP/s on ` +
        `${state.moduleLayout}.`
      : "");
  return (
    <figure className="roofline">
      <figcaption>Attainable rate against work per byte</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
        <line x1={FRAME.x} y1={bottom} x2={FRAME.x + FRAME.w} y2={bottom} className="roof-axis" />
        <line x1={FRAME.x} y1={FRAME.y} x2={FRAME.x} y2={bottom} className="roof-axis" />
        <polyline points={one} className={dual ? "roof-line roof-other" : "roof-line roof-current"} />
        <polyline points={two} className={dual ? "roof-line roof-current" : "roof-line roof-other"} />
        <line x1={ridgeOne.x} y1={ridgeOne.y} x2={ridgeOne.x} y2={bottom} className="roof-drop" />
        <line x1={ridgeTwo.x} y1={ridgeTwo.y} x2={ridgeTwo.x} y2={bottom} className="roof-drop" />
        <text x={ridgeOne.x} y={bottom + 11} textAnchor="middle" className="roof-tick">
          {fmt(data.ridgeOne)}
        </text>
        <text x={ridgeTwo.x} y={bottom + 11} textAnchor="middle" className="roof-tick">
          {fmt(data.ridgeTwo)}
        </text>
        <text x={FRAME.x} y={bottom + 11} textAnchor="middle" className="roof-tick">
          1
        </text>
        <text x={FRAME.x + FRAME.w} y={bottom + 11} textAnchor="end" className="roof-tick">
          256
        </text>
        <text x={FRAME.x + FRAME.w / 2} y={H - 4} textAnchor="middle" className="roof-label">
          operations per byte read (FLOP/B)
        </text>
        <text x={FRAME.x - 4} y={ridgeOne.y + 3} textAnchor="end" className="roof-tick">
          {fmt(data.peakGflops)}
        </text>
        <text x={FRAME.x + 3} y={FRAME.y + 2} className="roof-label">
          GFLOP/s
        </text>
        <text x={FRAME.x + FRAME.w} y={ridgeOne.y - 5} textAnchor="end" className="roof-label">
          graphics' ceiling (estimate)
        </text>
        <line x1={LEGEND_X} y1={bottom - 26} x2={LEGEND_X + 14} y2={bottom - 26} className={dual ? "roof-line roof-current" : "roof-line roof-other"} />
        <text x={LEGEND_X + 18} y={bottom - 23} className="roof-label">
          two channels
        </text>
        <line x1={LEGEND_X} y1={bottom - 12} x2={LEGEND_X + 14} y2={bottom - 12} className={dual ? "roof-line roof-other" : "roof-line roof-current"} />
        <text x={LEGEND_X + 18} y={bottom - 9} className="roof-label">
          one channel
        </text>
        {here && state && (
          <>
            <line x1={here.x} y1={here.y} x2={here.x} y2={bottom} className="roof-drop roof-pass" />
            <circle cx={here.x} cy={here.y} r={4} className="roof-dot" />
            <text
              x={dual && state.bound === "memory" ? here.x - 7 : here.x + 7}
              y={dual && state.bound === "memory" ? here.y - 5 : here.y + 13}
              textAnchor={dual && state.bound === "memory" ? "end" : "start"}
              className="roof-value"
            >
              {fmt(state.attainableGflops)}
            </text>
          </>
        )}
      </svg>
      <p className="mini">{data.note}</p>
    </figure>
  );
}
