import type { BoundRow, PackPhase, PackState } from "../types";
import { fewestText } from "../volumeBound";

const PHASE_LABEL: Record<PackPhase, string> = {
  fleet: "fleet listed, no servers",
  pack: "packing",
  packed: "packed",
  fault: "feed A lost",
  outcome: "outcome",
};

const fmt = (n: number) => n.toLocaleString("en-US");

export function PackCounters({
  state,
  stepIndex,
  stepCount,
  bound,
  boundNote,
}: {
  state: PackState | null;
  stepIndex: number;
  stepCount: number;
  // This scenario's row of GET /api/bounds, once loaded.
  bound: BoundRow | null;
  boundNote: string;
}) {
  const rows: [string, string][] = state
    ? [
        ["phase", PHASE_LABEL[state.phase]],
        ["step", `${stepIndex + 1} / ${stepCount}`],
        ["servers opened", String(state.serverCount)],
        ["workloads placed", `${state.workloadsPlaced} / ${state.workloadsTotal}`],
        ["workloads that fit no server", String(state.workloadsUnplaceable)],
        ["opened by cores", String(state.openedByCores)],
        ["opened by memory", String(state.openedByMemory)],
        ["opened by accelerator positions", String(state.openedByAccelerators)],
        ["opened by power", String(state.openedByPower)],
        ["cores in use", `${fmt(state.usedCores)} / ${fmt(state.boughtCores)}`],
        ["cores stranded", fmt(state.strandedCores)],
        ["memory in use", `${fmt(state.usedMemoryGb)} / ${fmt(state.boughtMemoryGb)} GB`],
        ["memory stranded", `${fmt(state.strandedMemoryGb)} GB`],
        ["accelerator positions in use", `${state.usedAccelerators} / ${state.boughtAcceleratorSlots}`],
        ["fleet draw (illustrative)", `${fmt(state.fleetWatts)} W`],
        ["servers over a limit", String(state.serversOverLimit)],
        ["servers dark", String(state.serversDark)],
        ["workloads offline", String(state.workloadsOffline)],
      ]
    : [];
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {rows.map(([label, value]) => (
        <div className="stat" key={label}>
          <span>{label}</span>
          <span>{value}</span>
        </div>
      ))}
      {bound && (
        <>
          <div className="stat pack-proof-stat">
            <span>fewest servers possible, without a spare</span>
            <span>{fewestText(bound)}</span>
          </div>
          <div className="mini pack-proof" style={{ marginTop: 8 }}>
            {bound.sentence} {boundNote}
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Stranded means bought and unusable: free capacity on a server that
        no workload still waiting could fit on. Cores in use, stranded and
        still open sum to the cores bought on every step, and the same holds
        for memory. The server limits are Dell&apos;s figures. The workloads,
        their wattages and the draw of an empty server are illustrative, and
        the packing is first-fit decreasing, not a sizing tool.
      </div>
    </div>
  );
}
