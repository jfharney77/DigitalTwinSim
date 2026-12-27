import { efficiencyChart } from "../charts";
import type { BudgetState, CurvePoint } from "../types";

// The 80 PLUS Platinum minimums as a line, with the trace's step riding it.

const BOX = { x: 34, y: 10, w: 196, h: 96 };

export function EfficiencyCurve({ curve, state }: { curve: CurvePoint[]; state: BudgetState }) {
  if (curve.length === 0) return null;
  const chart = efficiencyChart(curve, state.loadPercent, state.efficiencyPercent, BOX);
  return (
    <svg viewBox="0 0 240 140" role="img" aria-labelledby="eff-t eff-d" className="chart efficiency-curve">
      <title id="eff-t">Supply efficiency against load</title>
      <desc id="eff-d">
        The least efficiency an 80 PLUS Platinum supply must reach, against load as a percent of
        its rating: 90 percent at 20 percent load, 92 at 50 and 89 at full load, joined by
        straight lines and held flat below 20 percent, where nothing is certified. A dot marks
        this step at {state.loadPercent} percent load and {state.efficiencyPercent} percent
        efficiency: {state.wallWatts} watts from the wall for {state.dcLoadWatts} delivered.
      </desc>
      {chart.yTicks.map((t) => (
        <g key={t.label}>
          <line className="chart-grid" x1={BOX.x} x2={BOX.x + BOX.w} y1={t.y} y2={t.y} />
          <text className="chart-tick" x={t.x - 6} y={t.y + 4} textAnchor="end">{t.label}</text>
        </g>
      ))}
      {chart.xTicks.map((t) => (
        <text key={t.label} className="chart-tick" x={t.x} y={t.y + 15} textAnchor="middle">{t.label}</text>
      ))}
      <text className="chart-axis" x={BOX.x + BOX.w / 2} y={134} textAnchor="middle">
        Load, % of 500 W
      </text>
      <path className="chart-tolerance" d={chart.line} />
      {chart.certified.map((m) => (
        <rect key={m.x} className="chart-intel" x={m.x - 3} y={m.y - 3} width={6} height={6} />
      ))}
      <circle className="chart-dot" data-point={state.phase} cx={chart.point.x} cy={chart.point.y} r={5} />
    </svg>
  );
}
