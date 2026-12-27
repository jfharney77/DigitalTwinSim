import type { Arithmetic, ConsolidatePhase, ConsolidateState } from "../types";

const PHASE_LABEL: Record<ConsolidatePhase, string> = {
  legacy: "old row carries everything",
  rack: "new server racked",
  power: "standby power only",
  post: "cores coming online",
  join: "joined; sum checked",
  pilot: "pilot move",
  migrate: "moving the row",
  soak: "both sides powered",
  retire: "old row powered off",
  reclaim: "old row pulled",
  consolidated: "consolidated",
};

function hours(h: number): string {
  if (h < 48) return `${h} h`;
  return `day ${Math.floor(h / 24)}`;
}

export function ConsolidateCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: ConsolidateState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const s = state;
  return (
    <div className="an-panel">
      <h2>Ledger</h2>
      <div className="stat">
        <span>phase</span>
        <span>{s ? PHASE_LABEL[s.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>workloads stranded</span>
        <span>{s ? s.workloadsStranded : 0}</span>
      </div>
      <div className="stat">
        <span>old servers retired</span>
        <span>{s ? `${s.oldServersRetired} / 13` : "0 / 13"}</span>
      </div>
      <div className="stat">
        <span>workloads on the old row</span>
        <span>{s ? s.workloadsOnOld : "—"}</span>
      </div>
      <div className="stat">
        <span>workloads on the R9825</span>
        <span>{s ? s.workloadsOnNew : "—"}</span>
      </div>
      <div className="stat">
        <span>planned restarts</span>
        <span>{s ? s.plannedRestarts : 0}</span>
      </div>
      <div className="stat">
        <span>old servers powered</span>
        <span>{s ? `${s.oldServersPowered} / 13` : "—"}</span>
      </div>
      <div className="stat">
        <span>R9825 cores committed</span>
        <span>{s ? `${s.coresCommittedNew} / ${s.coresOnlineNew}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>old row power</span>
        <span>{s ? `${s.oldWatts.toLocaleString()} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>R9825 power</span>
        <span>{s ? `${s.newWatts.toLocaleString()} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>total power</span>
        <span>{s ? `${s.totalWatts.toLocaleString()} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>rack units occupied</span>
        <span>{s ? `${s.rackUnitsOccupied}U` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{s ? hours(s.elapsedHours) : "—"}</span>
      </div>
      {arithmetic && (
        <div className="mini" style={{ marginTop: 8 }}>
          The sum: {arithmetic.oldServers} × {arithmetic.oldCoresEach} ={" "}
          {arithmetic.oldCoresTotal} old cores against {arithmetic.newCores}{" "}
          new, counting a new core as one old core. {arithmetic.coreHeadroom}{" "}
          cores spare. By that count {arithmetic.fitByCoresThisBuild} servers
          of this build would fit, and {arithmetic.fitByCoresDenseBuild} of a{" "}
          {arithmetic.denseBuildCoresEach}-core build.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Workloads on the old row, on the R9825 and stranded sum to 104 on
        every step. Stranded counts workloads on a server that is off; it is
        computed server by server and reads zero throughout. A server is
        retired only when it is both empty and off. The R9825&apos;s core
        count and size are Dell&apos;s. The old row&apos;s build, every wattage
        and every duration are this twin&apos;s and illustrative.
      </div>
    </div>
  );
}
