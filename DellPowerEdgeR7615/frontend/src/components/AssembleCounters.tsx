import type { AssembleState, BuildVerdict } from "../types";

// The trace step's counters: the DIMM label against the speed it runs at,
// the peak bandwidth that gives, and the GPU kit's answer.
export function AssembleCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: AssembleState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  const shown = s && s.step >= 1;
  return (
    <div className="an-panel">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>DIMM label</span><span>{s ? `${s.dimmLabelMts} MT/s` : "—"}</span></div>
      <div className="stat"><span>runs at</span><span className="dimm-run">{shown ? `${s.dimmRunMts} MT/s` : "—"}</span></div>
      <div className="stat"><span>peak bandwidth</span><span className="peak-bw">{shown ? `${s.peakBandwidthGbs} GB/s` : "—"}</span></div>
      <div className="stat"><span>on the label only</span><span>{shown ? `${s.bandwidthLostToLabelGbs} GB/s` : "—"}</span></div>
      <div className="stat"><span>per core (peak)</span><span>{shown ? `${s.perCoreGbs} GB/s on ${s.cores} cores` : "—"}</span></div>
      <div className="stat">
        <span>GPUs</span>
        <span className="gpu-verdict">
          {s ? (s.gpus === 0 ? "none" : `${s.gpus}: ${s.legal ? "legal" : `refused (${s.rule})`}`) : "—"}
        </span>
      </div>
      <div className="mini">
        Peak bandwidth is 12 channels x the run speed x 8 bytes, a ceiling, not
        what a program achieves.
      </div>
    </div>
  );
}

// The reader's own build, answered by POST /api/verdict.
export function VerdictPanel({ verdict }: { verdict: BuildVerdict }) {
  const v = verdict;
  return (
    <section className="an-panel verdict-panel">
      <h2>Your build, by Dell&apos;s pages</h2>
      <p className={v.legal ? "verdict ok" : "verdict refused"}>
        <strong>{v.legal ? "Allowed." : "Not allowed."}</strong> {v.reason}
      </p>
      {!v.legal && (
        <p className="mini">
          {v.ruleText} ({v.ruleSource})
        </p>
      )}
      <p className="mini">
        DIMMs labelled {v.dimmLabelMts} MT/s run at {v.dimmRunMts} MT/s: {v.memoryGb} GB, {v.peakBandwidthGbs} GB/s
        peak, {v.perCoreGbs} GB/s per core
        {v.bandwidthLostToLabelGbs > 0 ? `; ${v.bandwidthLostToLabelGbs} GB/s of the label is never used` : ""}.
      </p>
    </section>
  );
}
