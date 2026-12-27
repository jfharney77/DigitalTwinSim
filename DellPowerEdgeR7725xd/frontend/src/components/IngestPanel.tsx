import type { IngestResponse, IngestState } from "../types";

// The write path: what each direction of each network carries, then the write
// ceiling by protection, which does not change from step to step.
export function IngestPanel({
  ingest,
  state,
}: {
  ingest: IngestResponse;
  state: IngestState | null;
}) {
  const bars: [string, number, number][] = state
    ? [
        ["Network in", state.wireInGbps, state.wireCeilingGbps],
        ["Network out", state.wireOutGbps, state.wireCeilingGbps],
        ...(ingest.network === "separate"
          ? ([
              ["Replica net in", state.replicaNetInGbps, state.wireCeilingGbps],
              ["Replica net out", state.replicaNetOutGbps, state.wireCeilingGbps],
            ] as [string, number, number][])
          : []),
        ["Drive writes", state.driveWriteGbps, state.driveWriteCeilingGbps],
      ]
    : [];
  const top = state ? state.driveWriteCeilingGbps : 1;
  return (
    <section className="ledger" aria-label="Gigabytes a second on the write path">
      <h2>Wire in, wire out, drives</h2>
      {bars.map(([name, now, can]) => (
        <div className="ledger-row" key={name}>
          <span>{name}</span>
          <span className="ledger-track" aria-hidden="true">
            <span className="ledger-can" style={{ width: `${(100 * can) / top}%` }}>
              <span className="ledger-now" style={{ width: `${(100 * now) / can}%` }} />
            </span>
          </span>
          <span>
            {now} of {can} GB/s
          </span>
        </div>
      ))}

      <h2>
        Writes at {ingest.writeCeilingGbps} GB/s, reads at {ingest.readCeilingGbps} GB/s
      </h2>
      <table>
        <thead>
          <tr>
            <th>protection across nodes</th>
            <th>shared network, GB/s</th>
            <th>separate replica network, GB/s</th>
          </tr>
        </thead>
        <tbody>
          {ingest.ceilings.map((c) => (
            <tr key={c.id}>
              <td>{c.name}</td>
              <td>{c.sharedGbps}</td>
              <td>{c.separateGbps}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>{ingest.pathNote}</p>
      <p className="mini">{ingest.driveNote}</p>
    </section>
  );
}

export function IngestCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: IngestState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const rows: [string, string][] = state
    ? [
        ["step", stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"],
        ["clients write", `${state.clientWriteGbps} GB/s`],
        ["network in", `${state.wireInGbps} of ${state.wireCeilingGbps} GB/s`],
        ["network out", `${state.wireOutGbps} of ${state.wireCeilingGbps} GB/s`],
        ["replica net, each way", `${state.replicaNetInGbps} GB/s`],
        ["peers' copies received", `${state.replicaGbps} GB/s`],
        ["written to the drives", `${state.driveWriteGbps} of ${state.driveWriteCeilingGbps} GB/s`],
        ["drive write rating used", `${state.driveWritePercent}%`],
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
        GB/s is billions of bytes a second, each direction of a network counted
        on its own. The demand, the copies and the write path are illustrative.
      </div>
    </div>
  );
}
