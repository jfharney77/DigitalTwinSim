import { strandedBand, strandedSentence, stripScale } from "../batteryStrip";
import type { SimState, Summary } from "../types";

// The -48 V battery strip (TI-042). One voltage axis, two thresholds measured
// at two different places: the supply's minimum at the server end of the
// cable, the disconnect at the battery end. The hatched band is charge the
// server cannot reach at this load.

const W = 600;

export function BatteryStrip({ state, summary }: { state: SimState; summary: Summary }) {
  const { batteryVoltageV: batt, inputVoltageV: input } = state;
  const { batteryDropoutV: drop, disconnectV, supplyMinV, strandedPct } = summary;
  if (
    batt === undefined || input === undefined || drop === undefined ||
    disconnectV === undefined || supplyMinV === undefined || strandedPct === undefined
  ) {
    return null;
  }
  const scale = stripScale(drop, W);
  const band = strandedBand(drop, disconnectV);
  const anchor = (x: number) => (x < 90 ? "start" : x > W - 90 ? "end" : "middle");
  const mark = (volts: number, y: number, text: string) => {
    const x = scale.x(volts);
    return (
      <text x={x} y={y} textAnchor={anchor(x)} className="battery-label">{text}</text>
    );
  };

  return (
    <div className="battery-strip">
      <svg
        viewBox={`0 0 ${W} 112`}
        role="img"
        aria-label={
          `Battery ${batt.toFixed(1)} volts with ${state.batteryPct?.toFixed(1)}% charge left, ` +
          `supply input ${input.toFixed(1)} volts. ${strandedSentence(drop, disconnectV, strandedPct)}`
        }
      >
        <defs>
          <pattern id="stranded-hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="7" className="battery-hatch" />
          </pattern>
        </defs>
        <rect x="0" y="38" width={W} height="26" rx="4" className="battery-axis" />
        {band && (
          <rect
            x={scale.x(band[0])} y="38"
            width={scale.x(band[1]) - scale.x(band[0])} height="26"
            fill="url(#stranded-hatch)" className="battery-band"
          />
        )}
        <rect x={scale.x(supplyMinV) - 1.5} y="34" width="3" height="34" className="battery-threshold" />
        <rect x={scale.x(disconnectV) - 1.5} y="34" width="3" height="34" className="battery-threshold" />
        <circle cx={scale.x(batt)} cy="46" r="6" className="battery-now" />
        <circle cx={scale.x(input)} cy="57" r="5" className="battery-input" />
        {mark(batt, 16, `battery ${batt.toFixed(1)} V`)}
        {mark(input, 30, `server end ${input.toFixed(1)} V`)}
        {mark(supplyMinV, 84, `supply stops ${supplyMinV.toFixed(0)} V`)}
        {mark(disconnectV, 101, `disconnect opens ${disconnectV.toFixed(0)} V`)}
      </svg>
      <div className="mini battery-note">
        {state.batteryPct?.toFixed(1)}% charge left · {state.cableLossW?.toFixed(0)} W lost in the cable.{" "}
        {strandedSentence(drop, disconnectV, strandedPct)} The supply's minimum is measured at the
        server end, the disconnect at the battery. Both limits are estimates.
      </div>
    </div>
  );
}
