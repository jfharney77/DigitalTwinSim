import type { PopulationState } from "../types";

// The dimm-fails counters. An unbalanced build has no published bandwidth,
// so none is shown.
export function PopulationCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PopulationState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  return (
    <div className="an-panel population-counters">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>memory in use</span><span className="pop-capacity">{s ? `${s.memoryGb} GB` : "—"}</span></div>
      <div className="stat"><span>channels populated</span><span className="pop-channels">{s ? `${s.channelsPopulated} of 12` : "—"}</span></div>
      <div className="stat">
        <span>peak bandwidth</span>
        <span className="peak-bw">
          {s ? (s.peakBandwidthGbs === null ? "not published" : `${s.peakBandwidthGbs} GB/s`) : "—"}
        </span>
      </div>
      <div className="stat"><span>healthy modules removed</span><span className="pop-healthy">{s ? s.healthyRemoved : "—"}</span></div>
      {s?.ruleText && <div className="mini">Dell: {s.ruleText}</div>}
    </div>
  );
}
