import type { BackupState } from "../types";
import { bindingLabel, duration } from "../backupClock";

// The trace step's counters: where the story is, what is moving, what holds
// it back, and the processor's share. The last two rows are the claim.
export function BackupCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BackupState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  return (
    <div className="an-panel backup-counters">
      <h2>
        Step {stepCount ? stepIndex + 1 : 0} of {stepCount}
      </h2>
      <div className="stat"><span>time into the story</span><span className="story-time">{s ? duration(s.elapsedHours) : "—"}</span></div>
      <div className="stat"><span>written</span><span>{s ? `${s.tbWritten} TB` : "—"}</span></div>
      <div className="stat"><span>read back</span><span>{s ? `${s.tbRead} TB` : "—"}</span></div>
      <div className="stat"><span>moving now</span><span className="rate-now">{s ? `${Math.round(s.rateMbs).toLocaleString("en-US")} MB/s` : "—"}</span></div>
      <div className="stat"><span>what sets that rate</span><span className="binding-now">{s ? (s.binding ? bindingLabel(s.binding) : "nothing is moving") : "—"}</span></div>
      <div className="stat"><span>cores busy</span><span className="cores-busy">{s ? `${s.cpuBusyCores} of ${s.clock.cores}` : "—"}</span></div>
      <div className="stat"><span>stages the processor limits</span><span className="cpu-bound-now">{s ? s.cpuBoundStages : "—"}</span></div>
      <div className="stat"><span>same moment on the 32-core EPYC 9335</span><span className="largest-time">{s ? duration(s.largestCpuElapsedHours) : "—"}</span></div>
      <div className="mini">
        Estimates: the drive&apos;s speeds and seeks, the datastore&apos;s size and the per-core rates are the
        twin&apos;s, not Dell&apos;s.
      </div>
    </div>
  );
}
