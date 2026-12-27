import type { BandwidthResponse, BandwidthState } from "../types";

// The same three places at every step, as bars against the drives' capability,
// then the comparisons that do not change from step to step.
export function LedgerPanel({
  ledger,
  state,
}: {
  ledger: BandwidthResponse;
  state: BandwidthState | null;
}) {
  const top = state ? state.pcieCeilingGbps : 1;
  const bars: [string, number, number][] = state
    ? [
        ["Drives", state.driveReadGbps, state.driveSideGbps],
        ["PCIe drive links", state.pcieGbps, state.pcieCeilingGbps],
        ["Network", state.wireGbps, state.wireCeilingGbps],
      ]
    : [];
  return (
    <section className="ledger" aria-label="Gigabytes a second at three places">
      <h2>Drives, links, wire</h2>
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

      <h2>What is installed, against 800 GbE</h2>
      <table>
        <thead>
          <tr>
            <th>layout</th>
            <th>drives, GB/s</th>
            <th>wire, GB/s</th>
            <th>ratio</th>
          </tr>
        </thead>
        <tbody>
          {ledger.layouts.map((l) => (
            <tr key={l.id}>
              <td>
                {l.name}
                <span className="mini">{l.basis}</span>
              </td>
              <td>{l.driveSideGbps}</td>
              <td>{l.wireGbps}</td>
              <td>{l.ratio.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>{ledger.thresholdNote}</p>

      <h2>Two ways to rebuild one drive</h2>
      <table>
        <thead>
          <tr>
            <th>rebuild</th>
            <th>rebuilds, GB/s</th>
            <th>on the wire, GB/s</th>
            <th>clients get, GB/s</th>
            <th>hours</th>
          </tr>
        </thead>
        <tbody>
          {ledger.rebuilds.map((r) => (
            <tr key={r.id}>
              <td>{r.name}</td>
              <td>{r.rebuildGbps}</td>
              <td>{r.onWireGbps}</td>
              <td>{r.clientGbps}</td>
              <td>{r.hours.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        Times are bandwidth alone for a full 15.36 TB drive: no processor cost and no throttle.
      </p>

      <h2>
        Open question: {ledger.lanes.asked} lanes asked, up to {ledger.lanes.offered} offered
      </h2>
      <p>{ledger.lanes.statement}</p>
      <ul>
        {ledger.lanes.readings.map((r) => (
          <li key={r.id}>{r.statement}</li>
        ))}
      </ul>
    </section>
  );
}
