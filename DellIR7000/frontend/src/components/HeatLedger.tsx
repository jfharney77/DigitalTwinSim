import type { RackAnatomy } from "../types";
import {
  GAUGE_MAX_K,
  gaugeFill,
  heatRibbons,
  idleText,
  kilowatts,
  ribbonPath,
  type LedgerStep,
} from "../heatRibbons";

export type { LedgerStep };

// DCI-246: where the heat goes, drawn under the map. Two ribbons drop from
// below the cold plates and the rear door onto one bar, all on one scale.
// Nothing here moves: the moving part is the map's own flow markers.

export const HEAT_STRIP_HEIGHT = 22;

const LIQUID = "#3d8bd9";
const AIR = "#9adbe8";
const TEXT = "#d5deea";
const QUIET = "#9fb0c6";

export function HeatLedger({
  step,
  anatomy,
  margin,
  top,
}: {
  step: LedgerStep;
  anatomy: RackAnatomy;
  margin: number;
  top: number;
}) {
  const g = heatRibbons(step, anatomy.regions);
  const W = anatomy.width + 2 * margin;
  const y0 = top + 4.6; // ribbons leave their sources
  const y1 = top + 14; // and land on the bar
  const barH = 2.4;
  const tubeH = 12.4;
  const tubeX = margin + 1.5;
  const fill = gaugeFill(step.riseK) * tubeH;
  const share = g ? `${(g.share * 100).toFixed(1)}%` : "";
  const label = g
    ? `Heat ledger: cold plates ${kilowatts(step.liquidWatts)} (${share}) plus rear door ` +
      `${kilowatts(step.airWatts)} equals IT load ${kilowatts(step.itLoadWatts)}. ` +
      `Computed coolant rise ${step.riseK.toFixed(2)} K.`
    : `Heat ledger: ${idleText(step)}`;
  return (
    <g className="heat-ledger" role="img" aria-label={label}>
      <rect
        x={0.5}
        y={top}
        width={W - 1}
        height={HEAT_STRIP_HEIGHT - 0.5}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />
      {!g && (
        <text
          x={W / 2}
          y={top + HEAT_STRIP_HEIGHT / 2 + 0.6}
          textAnchor="middle"
          fill={TEXT}
          fontSize={2}
        >
          {idleText(step)}
        </text>
      )}
      {g && (
        <>
          <path data-ribbon="liquid" d={ribbonPath(g.liquid, y0, y1, margin)} fill={LIQUID} />
          <path data-ribbon="air" d={ribbonPath(g.air, y0, y1, margin)} fill={AIR} />
          <text
            x={g.liquid.fromX + g.liquid.width + margin}
            y={top + 3.2}
            textAnchor="end"
            fill={TEXT}
            fontSize={1.9}
          >
            {`Cold plates ${kilowatts(step.liquidWatts)}, ${share}`}
          </text>
          <text x={W - 2} y={top + 3.2} textAnchor="end" fill={TEXT} fontSize={1.9}>
            {`Rear door ${kilowatts(step.airWatts)}`}
          </text>
          <rect
            data-ledger-bar
            x={g.bar.x + margin}
            y={y1}
            width={g.bar.width}
            height={barH}
            fill="#4b5a70"
          />
          {/* The sum: where the two ribbons end, measured from the bar's start. */}
          <line
            data-sum-tick
            x1={g.bar.x + g.liquid.width + g.air.width + margin}
            x2={g.bar.x + g.liquid.width + g.air.width + margin}
            y1={y1 - 0.6}
            y2={y1 + barH + 0.9}
            stroke={TEXT}
            strokeWidth={0.35}
          />
          <line
            x1={g.floorX + margin}
            x2={g.floorX + margin}
            y1={y1}
            y2={y1 + barH + 0.9}
            stroke={QUIET}
            strokeWidth={0.25}
          />
          <text
            x={g.floorX + margin}
            y={y1 + barH + 3}
            textAnchor="middle"
            fill={QUIET}
            fontSize={1.7}
          >
            85%
          </text>
          <text
            x={g.bar.x + g.bar.width + margin + 1.4}
            y={y1 + barH / 2 + 0.7}
            fill={TEXT}
            fontSize={1.9}
          >
            {`IT load ${kilowatts(step.itLoadWatts)}`}
          </text>
          <g data-rise-gauge>
            <text x={tubeX - 0.1} y={top + 3.2} fill={TEXT} fontSize={1.9}>
              Coolant rise
            </text>
            <rect
              x={tubeX}
              y={y0}
              width={1.8}
              height={tubeH}
              rx={0.9}
              fill="#1b2636"
              stroke={QUIET}
              strokeWidth={0.2}
            />
            <rect
              x={tubeX + 0.4}
              y={y0 + tubeH - fill}
              width={1}
              height={fill}
              rx={0.5}
              fill="#f0a35e"
            />
            <text
              x={tubeX + 2.8}
              y={y0 + tubeH - fill + 0.7}
              fill={TEXT}
              fontSize={1.9}
            >
              {`${step.riseK.toFixed(2)} K`}
            </text>
          </g>
        </>
      )}
    </g>
  );
}

/** What the strip's marks mean, under the map in page text. */
export function HeatLedgerNote() {
  return (
    <div className="mini heat-ledger-note">
      The strip under the map draws the heat on one scale: the ribbon from the
      cold plates and the ribbon from the rear door add up to the IT load bar.
      The 85% mark is the least the liquid may carry. The coolant rise is
      computed from this step's heat and flow with one heat capacity at 40 °C,
      on a 0 to {GAUGE_MAX_K} K gauge. It is a design-point figure, not a
      measurement, and the watts and flows are illustrative.
    </div>
  );
}
