// The supply's efficiency curve under the map, with a dot at the current
// step's load (DCI-271). The curve is the response's own points; the dot is
// the step's own ledger.
import { FAMILY_COLOURS } from "@twinsim/twin-ui";
import type { BudgetState, EfficiencyPoint } from "../types";

const W = 300;
const H = 112;
const x = (load: number) => 34 + (load / 100) * (W - 46);
const y = (eff: number) => 8 + ((96 - eff) / 28) * (H - 30);
const SMALL_SUPPLY_W = 360;

// The same straight lines the engine draws between the same points.
function onCurve(curve: EfficiencyPoint[], load: number): number {
  for (let i = 1; i < curve.length; i++) {
    const a = curve[i - 1];
    const b = curve[i];
    if (load <= b.loadPercent) {
      const t = (load - a.loadPercent) / (b.loadPercent - a.loadPercent);
      return a.efficiencyPercent + t * (b.efficiencyPercent - a.efficiencyPercent);
    }
  }
  return curve[curve.length - 1].efficiencyPercent;
}

export function EfficiencyStrip({ curve, state }: { curve: EfficiencyPoint[]; state: BudgetState | null }) {
  if (curve.length < 2 || !state) return null;
  const points = (ps: EfficiencyPoint[]) =>
    ps.map((p) => `${x(p.loadPercent)},${y(p.efficiencyPercent)}`).join(" ");
  const firstCertified = curve.findIndex((p) => !p.estimated);
  const drawing = state.dcWatts > 0;
  const load = (state.dcWatts / state.psuRatingWatts) * 100;
  const smallLoad = (state.dcWatts / SMALL_SUPPLY_W) * 100;
  const smallEff = onCurve(curve, smallLoad);
  const n = (v: number) => v.toLocaleString("en-US");
  const label = `${state.efficiencyPercent.toFixed(1)}%`;

  return (
    <figure className="eff-strip">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={
          drawing
            ? `Supply efficiency against load. This step is at ${load.toFixed(1)}% load and ${label} efficiency.`
            : "Supply efficiency against load. This step draws no DC power."
        }
      >
        {[70, 80, 90].map((p) => (
          <text key={p} x={29} y={y(p) + 3} fontSize={9} textAnchor="end" className="fit-text">
            {p}%
          </text>
        ))}
        {[0, 20, 50, 100].map((p) => (
          <g key={p}>
            <line className="fit-tick" x1={x(p)} x2={x(p)} y1={H - 20} y2={H - 16} />
            <text x={x(p)} y={H - 6} fontSize={9} textAnchor={p === 100 ? "end" : "middle"} className="fit-text">
              {p === 100 ? "100% load" : `${p}%`}
            </text>
          </g>
        ))}
        <polyline className="eff-line eff-estimated" points={points(curve.slice(0, firstCertified + 1))} />
        <polyline className="eff-line" points={points(curve.slice(firstCertified))} />
        {state.phase === "idle" && (
          <g className="eff-small">
            <circle cx={x(smallLoad)} cy={y(smallEff)} r={3.5} fill="none" stroke={FAMILY_COLOURS.other.stroke} strokeWidth={1.4} />
            <text x={x(smallLoad) + 3} y={y(smallEff) + 16} fontSize={9} className="fit-text">
              {smallEff.toFixed(1)}% on a {SMALL_SUPPLY_W} W supply
            </text>
          </g>
        )}
        {drawing && (
          <g className="eff-now">
            <circle cx={x(load)} cy={y(state.efficiencyPercent)} r={4} className="eff-dot" />
            <text x={x(load) + 8} y={y(state.efficiencyPercent) + (load < 20 ? 8 : 16)} fontSize={10} fontWeight={700} className="fit-text eff-label">
              {label}
            </text>
          </g>
        )}
      </svg>
      <figcaption className="mini">
        {drawing
          ? `Wall = DC ÷ efficiency: ${n(state.dcWatts)} W ÷ ${label} = ${n(state.wallWatts)} W at the wall, at ${load.toFixed(1)}% of the ${n(state.psuRatingWatts)} W rating.`
          : "Nothing is drawing DC power at this step, so there is no point on the curve."}{" "}
        The dashed part, below 20% load, is this twin's estimate. The solid part joins the 80 PLUS Platinum minimums
        at 20%, 50% and 100%.
      </figcaption>
    </figure>
  );
}
