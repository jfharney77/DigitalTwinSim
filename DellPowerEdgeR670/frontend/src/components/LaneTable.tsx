import type { Basis, LaneState } from "../types";

const BASIS: Record<Basis, string> = {
  sourced: "Dell",
  "third-party": "third-party",
  illustrative: "the twin's",
  unpublished: "unpublished: the twin's assumption",
};

// The lane map of the current step, device by device.
export function LaneTable({ state }: { state: LaneState | null }) {
  if (!state) return null;
  const slots = state.devices.filter((d) => d.kind !== "nvme");
  const drives = state.devices.filter((d) => d.kind === "nvme");
  const perSocket = [0, 1].map((s) => drives.filter((d) => d.assumedSocket === s).length);
  return (
    <section className="an-card lane-table">
      <h2>Whose lanes each device rides</h2>
      <table className="an-table">
        <thead>
          <tr>
            <th>Device</th>
            <th>Lanes</th>
            <th>Processor</th>
            <th>Basis</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>{drives.length} E3.S drives</td>
            <td>x{drives[0]?.lanes ?? 0} each</td>
            <td>
              {perSocket[0]} on 0, {perSocket[1]} on 1
            </td>
            <td>{BASIS.unpublished}</td>
          </tr>
          {slots.map((d) => (
            <tr key={d.id}>
              <td>{d.label}</td>
              <td>x{d.lanes}</td>
              <td>{d.socket ?? "?"}</td>
              <td>{BASIS[d.socketBasis]}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {state.darkDevices.length > 0 && <p className="mini">Dark: {state.darkDevices.join(", ")}</p>}
    </section>
  );
}
