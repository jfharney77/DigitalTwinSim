import type { Basis, LaneState, Placement } from "../types";

const PLACEMENTS: { id: Placement; name: string; what: string }[] = [
  {
    id: "striped",
    name: "Striped",
    what: "Every read touches all drives and requests land on any card.",
  },
  {
    id: "aligned",
    name: "Aligned",
    what: "Each card serves only the drives on its own processor, which the software has to arrange.",
  },
  {
    id: "local",
    name: "Local",
    what: "The data is kept on the processor of the only card.",
  },
];

const BASIS: Record<Basis, string> = {
  sourced: "Dell",
  "third-party": "third-party",
  illustrative: "the twin's",
  unpublished: "unpublished: the twin's assumption",
};

// The lane map of the current step, device by device.
export function LaneTable({
  state,
  onPlacement,
}: {
  state: LaneState | null;
  onPlacement: (p: Placement) => void;
}) {
  if (!state) return null;
  const slots = state.devices.filter((d) => d.kind !== "nvme");
  const drives = state.devices.filter((d) => d.kind === "nvme");
  const perSocket = [0, 1].map((s) => drives.filter((d) => d.assumedSocket === s).length);
  return (
    <section className="an-card lane-table">
      <h2>Whose lanes each device rides</h2>
      {state.placement && (
        <div className="lane-placement">
          <div className="btnrow" role="group" aria-label="Data placement">
            {PLACEMENTS.map((p) => (
              <button
                key={p.id}
                className={state.placement === p.id ? "primary" : ""}
                aria-pressed={state.placement === p.id}
                disabled={p.id === "local" && state.nics > 1}
                onClick={() => onPlacement(p.id)}
              >
                {p.name}
              </button>
            ))}
          </div>
          <p className="mini">
            {PLACEMENTS.find((p) => p.id === state.placement)?.what}
          </p>
          <p className="lane-placement-result">
            {state.nics} card{state.nics === 1 ? "" : "s"}:{" "}
            {state.crossSocketGbps.toFixed(0)} of {state.servedGbps.toFixed(0)}{" "}
            GB/s cross UPI.
            {state.idleDrives.length > 0
              ? ` ${state.idleDrives.length} drives on the other processor take no part (dimmed on the map).`
              : ""}
          </p>
          <p className="mini">
            The switch changes the table and telemetry for this step. The
            step&apos;s text describes the trace&apos;s own placement.
            {state.nics > 1 ? " Local needs a single card." : ""}
          </p>
        </div>
      )}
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
