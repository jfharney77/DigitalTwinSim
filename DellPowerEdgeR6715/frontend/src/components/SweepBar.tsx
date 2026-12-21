import { SWEEP_AXIS_SECONDS, laneSummary, seconds2, sweep, sweepText } from "../channelLanes";
import type { Lane, LaneStep } from "../channelLanes";

// DCI-366: how long one pass over all installed memory would take at the
// bandwidth ceiling, on a fixed 0 to 5 second axis, with the twelve-DIMM
// build as the reference tick. Capacity over the ceiling: arithmetic, not a
// measurement. The sentences above it say what the lanes on the map show.
export function SweepBar({
  step,
  trace,
  lanes,
}: {
  step: LaneStep;
  trace: LaneStep[];
  lanes: Lane[];
}) {
  const s = sweep(step, trace);
  const pct = (x: number) => `${(100 * x).toFixed(2)}%`;
  return (
    <div className="sweep">
      <p className="sweep-lanes">
        {laneSummary(lanes, step).join(" ")} A lane is as wide as its channel's
        share of the ceiling, and a ring marks a channel with two DIMMs.
      </p>
      <div className="sweep-head">
        <span>Time to read all memory once (ceiling, not a measurement)</span>
        <strong className="sweep-value">
          {s.seconds === null ? "no memory" : `${seconds2(s.seconds)} s`}
        </strong>
      </div>
      <div
        className="sweep-track"
        role="img"
        aria-label={
          sweepText(s) +
          (s.referenceSeconds === null
            ? ""
            : ` The tick is the twelve-DIMM build, ${seconds2(s.referenceSeconds)} s.`)
        }
      >
        <div className="sweep-fill" style={{ width: pct(s.share) }} />
        {s.referenceSeconds !== null && (
          <div className="sweep-tick" style={{ left: pct(s.referenceShare) }} />
        )}
      </div>
      <div className="sweep-axis">
        <span>0 s</span>
        {s.referenceSeconds !== null && (
          <span className="sweep-ref" style={{ left: pct(s.referenceShare) }}>
            {seconds2(s.referenceSeconds)} s
          </span>
        )}
        <span>{SWEEP_AXIS_SECONDS} s</span>
      </div>
      <p className="mini sweep-note">
        {step.capacityGb.toLocaleString("en-US")} GB ÷{" "}
        {step.bandwidthGbps.toFixed(1)} GB/s. The ceiling is channels × MT/s ×
        8 bytes, so a real pass over memory takes longer than this.
        {s.referenceSeconds !== null &&
          " The tick is the build with one DIMM on each of the twelve channels."}
      </p>
    </div>
  );
}
