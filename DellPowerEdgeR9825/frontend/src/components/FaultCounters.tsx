import type { FaultPhase, FaultState } from "../types";

const PHASE_LABEL: Record<FaultPhase, string> = {
  running: "before the fault",
  fault: "board failed",
  restart: "restarting",
  degraded: "waiting for repair",
  repaired: "repaired",
};

const LIMIT = { "": "nothing", "no server": "no server", memory: "memory" };

export function FaultCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: FaultState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  const gb = (n: number) => `${n.toLocaleString("en-US")} GB`;
  const rows: [string, string | number][] = s
    ? [
        ["phase", PHASE_LABEL[s.phase]],
        ["step", `${stepIndex + 1} / ${stepCount}`],
        ["workloads down", s.workloadsDown],
        ["workloads running", s.workloadsOnNew],
        ["unplanned restarts", s.unplannedRestarts],
        ["held back by", LIMIT[s.limitedBy]],
        ["cores committed", `${s.coresCommittedNew} / ${s.coresOnlineNew}`],
        ["memory all 104 need", gb(s.memoryNeededGb)],
        ["memory on the survivor", s.memoryOnSurvivorGb ? gb(s.memoryOnSurvivorGb) : "no survivor"],
        ...(s.memoryOnSurvivorGb
          ? ([["in use on it", gb(s.memoryUsedOnSurvivorGb)]] as [string, string][])
          : []),
        ["power drawn", `${s.totalWatts.toLocaleString("en-US")} W`],
        ["rack units occupied", `${s.rackUnitsOccupied}U`],
        ["hour (illustrative)", s.elapsedHours],
      ]
    : [];
  return (
    <div className="an-panel">
      <h2>Ledger</h2>
      {rows.map(([k, v]) => (
        <div className="stat" key={k}>
          <span>{k}</span>
          <span>{v}</span>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        Running and down sum to 104 on every step. A down workload is started
        again from shared storage; none is moved live.
      </div>
    </div>
  );
}
