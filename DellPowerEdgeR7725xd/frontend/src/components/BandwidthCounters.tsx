import type { BandwidthState } from "../types";

export function BandwidthCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: BandwidthState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const rows: [string, string][] = state
    ? [
        ["step", stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"],
        ["drive side over wire", state.driveToWireRatio.toFixed(2)],
        ["on the wire", `${state.wireGbps} of ${state.wireCeilingGbps} GB/s`],
        ["read off the drives", `${state.driveReadGbps} of ${state.driveSideGbps} GB/s`],
        ["over the drive links", `${state.pcieGbps} of ${state.pcieCeilingGbps} GB/s`],
        ["rebuild on the wire", `${state.rebuildGbpsOnWire} GB/s`],
        ["rebuilding", `${state.rebuildGbps} GB/s`],
        ["clients get", `${state.clientGbps} GB/s`],
        ["spare drive bandwidth", `${state.headroomGbps} GB/s`],
        ["healthy drives", `${state.healthyDrives} of 24`],
      ]
    : [];
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      {rows.map(([name, value]) => (
        <div className="stat" key={name}>
          <span>{name}</span>
          <span>{value}</span>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        GB/s is billions of bytes a second. The 800 GbE is Dell's figure; the
        drive is the one in a reviewer's unit; client demand, the erasure code
        and the network rebuild's share are illustrative.
      </div>
    </div>
  );
}
