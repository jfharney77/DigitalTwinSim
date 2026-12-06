import { kindStyles } from "@twinsim/twin-ui";
import type { RegionKind } from "../types";
import {
  crossSections,
  describeCrossSections,
  fmtAmps,
  fmtKg,
  fmtLoss,
  fmtMm2,
  fmtSide,
} from "../crossSection";
import type { CrossSectionBlock, CrossSectionState } from "../crossSection";

// The two rack busbars cut across and drawn to one scale (DCI-041): a solid
// square for this design's conductor, a dashed one for the 54 V design's,
// each with a heat glow that follows its own I squared R at this step. The
// map above draws the two as strips of different widths; here the areas are
// what the eye compares. No animation: it redraws on each step.

const KINDS: readonly RegionKind[] = ["busbar", "ghost"];
const STYLE = kindStyles(KINDS);

// Drawing units. The larger square's side is BIG; everything else follows.
const W = 100;
const H = 50;
const BIG = 30;
const BASE = 39; // the line both squares stand on
const HEAT = "#ff7a3c";
const LABEL = "#b8c7d9";

export function BusbarCrossSection({
  state,
  block,
  step,
  labRun = false,
}: {
  state: CrossSectionState;
  block: CrossSectionBlock;
  step: number;
  // A lab run's solid square is the reader's own path.
  labRun?: boolean;
}) {
  const x = crossSections(state, block, step, BIG);
  if (x.unitsPerMm <= 0) return null;
  // The solid square on the left, the dashed one on the right, each centred
  // in its half so the pair keeps its place when a lab changes the voltage.
  const place = (cx: number, side: number) => ({
    x: cx - side / 2,
    y: BASE - side,
    cx,
    cy: BASE - side / 2,
  });
  const left = place(22, x.bar.side);
  const right = place(62, x.cf.side);
  const name = (volts: number, mine: boolean) =>
    mine && labRun ? `${volts} V, your path` : `${volts} V`;
  const glow = (id: string, p: ReturnType<typeof place>, side: number, opacity: number) => (
    <circle
      className="xsec-glow"
      data-glow={opacity.toFixed(4)}
      cx={p.cx}
      cy={p.cy}
      r={side * 0.75 + 5}
      fill={`url(#${id})`}
      opacity={opacity}
    />
  );
  return (
    <figure className="xsec" data-side-ratio={x.sideRatio.toFixed(3)}>
      <figcaption className="xsec-title">Busbar copper, cut across and drawn to scale</figcaption>
      <div className="xsec-body">
        <svg
          className="xsec-svg"
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={describeCrossSections(x)}
        >
          <defs>
            <radialGradient id="xsec-heat">
              <stop offset="0%" stopColor={HEAT} stopOpacity={0.95} />
              <stop offset="55%" stopColor={HEAT} stopOpacity={0.45} />
              <stop offset="100%" stopColor={HEAT} stopOpacity={0} />
            </radialGradient>
          </defs>
          <rect x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.6} />
          {glow("xsec-heat", left, x.bar.side, x.bar.glow)}
          {glow("xsec-heat", right, x.cf.side, x.cf.glow)}
          <rect
            className="xsec-bar"
            x={left.x}
            y={left.y}
            width={x.bar.side}
            height={x.bar.side}
            fill={STYLE.busbar.fill}
            stroke={STYLE.busbar.stroke}
            strokeWidth={0.4}
          />
          <rect
            className="xsec-bar xsec-bar-cf"
            x={right.x}
            y={right.y}
            width={x.cf.side}
            height={x.cf.side}
            fill={STYLE.ghost.fill}
            stroke={STYLE.ghost.stroke}
            strokeWidth={0.4}
            strokeDasharray="1.2 0.9"
          />
          <text x={left.cx} y={BASE + 4.6} textAnchor="middle" fill={LABEL} fontSize={3}>
            {name(x.bar.volts, true)}
          </text>
          <text x={left.cx} y={BASE + 8.6} textAnchor="middle" fill={LABEL} fontSize={2.6}>
            {fmtSide(x.bar.sideMm)}
          </text>
          <text x={right.cx} y={BASE + 4.6} textAnchor="middle" fill={LABEL} fontSize={3}>
            {name(x.cf.volts, false)}
          </text>
          <text x={right.cx} y={BASE + 8.6} textAnchor="middle" fill={LABEL} fontSize={2.6}>
            {fmtSide(x.cf.sideMm)}
          </text>
          {/* The scale both squares share. */}
          <line
            x1={W - 8 - x.scaleBar}
            y1={BASE}
            x2={W - 8}
            y2={BASE}
            stroke={LABEL}
            strokeWidth={0.5}
          />
          <line x1={W - 8 - x.scaleBar} y1={BASE - 1} x2={W - 8 - x.scaleBar} y2={BASE + 1} stroke={LABEL} strokeWidth={0.4} />
          <line x1={W - 8} y1={BASE - 1} x2={W - 8} y2={BASE + 1} stroke={LABEL} strokeWidth={0.4} />
          <text x={W - 8 - x.scaleBar / 2} y={BASE + 4.6} textAnchor="middle" fill={LABEL} fontSize={2.6}>
            {x.scaleBarMm} mm
          </text>
        </svg>
        <table className="cmp xsec-table">
          <thead>
            <tr>
              <th>one conductor of the pair</th>
              <th>{labRun ? "your path" : `${x.bar.volts} V DC`}</th>
              <th>{x.cf.volts} V today</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>current at this step</td>
              <td>{fmtAmps(x.bar.amps)}</td>
              <td>{fmtAmps(x.cf.amps)}</td>
            </tr>
            <tr>
              <td>cross-section</td>
              <td>{fmtMm2(x.bar.mm2)}</td>
              <td>{fmtMm2(x.cf.mm2)}</td>
            </tr>
            <tr>
              <td>copper in the pair</td>
              <td>{fmtKg(x.bar.copperKg)}</td>
              <td>{fmtKg(x.cf.copperKg)}</td>
            </tr>
            <tr className="xsec-loss">
              <td>lost as heat at this step</td>
              <td>{fmtLoss(x.bar.lossWatts)}</td>
              <td>{fmtLoss(x.cf.lossWatts)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="mini xsec-caption">
        {block.caption} The glow is each busbar's own loss at this step,
        against the {x.cf.volts} V busbar's {fmtLoss(block.referenceLossWatts)} at
        the megawatt. Sizes assume square bars {block.busbarLengthM} m long; no
        busbar dimension is published.
      </p>
    </figure>
  );
}
