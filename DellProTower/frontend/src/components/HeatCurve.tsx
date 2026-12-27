import { HEAT_BOX, heatPath, heatScale, heatSentence, ticks } from "../heat";
import type { BuildState, CurvePoint, OrderEcho } from "../types";

// Heat left in each supply against DC load, with the current step marked.
// Two series: named at the line ends and told apart by dash as well as
// colour. The figures are in the table below it and in the sentence.
export function HeatCurve({
  curve,
  state,
  order,
}: {
  curve: CurvePoint[];
  state: BuildState | null;
  order: OrderEcho | null;
}) {
  if (curve.length === 0 || !order) return null;
  const box = HEAT_BOX;
  const scale = heatScale(curve);
  const smallOrdered = order.supply === "180";
  const dc = state?.dcWatts ?? 0;
  const sentence = heatSentence(
    dc,
    { name: order.supplyName, heat: state?.supplyHeatWatts ?? 0 },
    { name: order.otherSupplyName, heat: state?.otherSupplyHeatWatts ?? null },
  );
  const lastSmall = [...curve].reverse().find((p) => p.smallHeatWatts !== null);
  const lastLarge = curve[curve.length - 1];
  const smallHeat = smallOrdered ? state?.supplyHeatWatts : state?.otherSupplyHeatWatts;
  const largeHeat = smallOrdered ? state?.otherSupplyHeatWatts : state?.supplyHeatWatts;
  return (
    <div className="an-panel heat-curve">
      <h2>Heat left in the supply, by DC load</h2>
      <svg
        viewBox={`0 0 ${box.w} ${box.h}`}
        role="img"
        aria-label={`Supply heat against DC load for the 180 W Bronze and 360 W Platinum supplies. ${sentence}`}
      >
        {ticks(scale.maxHeat, 10).map((v) => (
          <g key={`y${v}`}>
            <line
              x1={box.left}
              x2={box.w - box.right}
              y1={scale.y(v)}
              y2={scale.y(v)}
              stroke="var(--dell-border)"
              strokeWidth={1}
            />
            <text x={box.left - 6} y={scale.y(v) + 4} textAnchor="end" fontSize={11} fill="var(--dell-muted)">
              {v}
            </text>
          </g>
        ))}
        {ticks(scale.maxDc, 60).map((v) => (
          <text key={`x${v}`} x={scale.x(v)} y={box.h - box.bottom + 16} textAnchor="middle" fontSize={11} fill="var(--dell-muted)">
            {v}
          </text>
        ))}
        <text x={box.left} y={box.h - 4} fontSize={11} fill="var(--dell-muted)">
          DC load, W
        </text>
        <text x={box.w - box.right} y={box.h - 4} textAnchor="end" fontSize={11} fill="var(--dell-muted)">
          heat in the supply, W (80 PLUS minimums; estimates below 20% load)
        </text>
        <path d={heatPath(curve, "small", scale)} fill="none" stroke="var(--dell-text)" strokeWidth={2} strokeDasharray="6 4" />
        <path d={heatPath(curve, "large", scale)} fill="none" stroke="var(--dell-blue)" strokeWidth={2} />
        {lastSmall && (
          <text
            x={scale.x(lastSmall.dcWatts) + 6}
            y={scale.y(lastSmall.smallHeatWatts ?? 0) + 4}
            fontSize={12}
            fill="var(--dell-text)"
          >
            180 W Bronze
          </text>
        )}
        <text
          x={scale.x(lastLarge.dcWatts) - 6}
          y={scale.y(lastLarge.largeHeatWatts) - 8}
          textAnchor="end"
          fontSize={12}
          fill="var(--dell-text)"
        >
          360 W Platinum
        </text>
        {dc > 0 && (
          <g className="heat-now">
            <line
              x1={scale.x(dc)}
              x2={scale.x(dc)}
              y1={box.top}
              y2={box.h - box.bottom}
              stroke="var(--dell-muted)"
              strokeWidth={1}
              strokeDasharray="2 3"
            />
            {smallHeat != null && (
              <circle cx={scale.x(dc)} cy={scale.y(smallHeat)} r={4.5} fill="var(--dell-text)" stroke="var(--dell-surface)" strokeWidth={2}>
                <title>{`180 W Bronze: ${smallHeat} W of heat at ${dc} W DC`}</title>
              </circle>
            )}
            {largeHeat != null && (
              <circle cx={scale.x(dc)} cy={scale.y(largeHeat)} r={4.5} fill="var(--dell-blue)" stroke="var(--dell-surface)" strokeWidth={2}>
                <title>{`360 W Platinum: ${largeHeat} W of heat at ${dc} W DC`}</title>
              </circle>
            )}
          </g>
        )}
      </svg>
      <p className="mini heat-sentence">{sentence}</p>
    </div>
  );
}
