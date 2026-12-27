import type { MemoryPhase, MemoryState } from "../types";

const PHASE_LABEL: Record<MemoryPhase, string> = {
  off: "off — racked, AC applied",
  power: "standby — iDRAC awake",
  post: "POST — DIMMs training",
  enumerate: "CXL devices enumerated",
  boot: "OS booted — three NUMA nodes",
  fill: "workload filling the DIMMs",
  spill: "DIMMs full — spilling to CXL",
  tier: "tiering — pages being sorted",
  steady: "steady — hot in DIMMs, cold in CXL",
};

function fmtWatts(w: number): string {
  return w >= 1000 ? `${Math.round(w / 10) / 100} kW` : `${w} W`;
}

function fmtGb(gb: number): string {
  return `${gb.toLocaleString("en-US")} GB`;
}

function fmtTime(s: number): string {
  if (s < 120) return `t+${s}s`;
  return `t+${Math.round(s / 60)} min`;
}

export function MemoryCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: MemoryState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>application changes</span>
        <span>{state ? state.applicationChanges : 0}</span>
      </div>
      <div className="stat">
        <span>swapped to disk</span>
        <span>{fmtGb(state?.swappedToDiskGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>memory online</span>
        <span>{fmtGb(state?.memoryOnlineGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>NUMA nodes (without CPUs)</span>
        <span>
          {state ? `${state.numaNodes} (${state.cpulessNodes})` : "0 (0)"}
        </span>
      </div>
      <div className="stat">
        <span>workload in DIMMs</span>
        <span>{fmtGb(state?.residentDimmGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>workload in CXL memory</span>
        <span>{fmtGb(state?.residentCxlGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>hot pages in CXL memory</span>
        <span>{fmtGb(state?.hotInCxlGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>migrated between tiers</span>
        <span>{fmtGb(state?.migratedGb ?? 0)}</span>
      </div>
      <div className="stat">
        <span>accesses served from CXL</span>
        <span>{state ? `${state.cxlAccessPercent.toFixed(1)}%` : "0.0%"}</span>
      </div>
      <div className="stat">
        <span>mean access latency</span>
        <span>
          {state && state.meanAccessNs > 0 ? `${state.meanAccessNs} ns` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>server power</span>
        <span>{state ? fmtWatts(state.powerWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? fmtTime(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Application changes stays at zero: the CXL memory arrives as a NUMA
        node, and the workload uses it through the kernel like any other
        memory. Swapped to disk stays at zero because the overflow fits in
        that node. Watch the last two rows instead. The amount of workload in
        CXL memory is the same before and after tiering; what changes is
        which pages are there, and the latency follows. Slot counts, capacities and the 300 ns
        upper bound are published figures; the workload, its hot set, the
        access split, watts and timings are illustrative.
      </div>
    </div>
  );
}
