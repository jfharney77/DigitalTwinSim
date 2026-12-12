import type { EstimateRow, TableRow } from "../types";

// The per-socket and per-core table, every number from the backend
// (app/memory.py: table()). The counterfactual row is drawn dashed and says
// it is not on Dell's spec sheet; it is never offered as an option.
export function BandwidthTable({ rows, estimates }: { rows: TableRow[]; estimates: EstimateRow[] }) {
  if (rows.length === 0) return null;
  return (
    <div className="an-card uc-build bw-table">
      <h3>Bandwidth a socket and a core</h3>
      <p className="mini">
        Ceilings are arithmetic: channels × MT/s × 8 bytes, then divided by
        the cores. They are not measurements.
      </p>
      <table>
        <thead>
          <tr>
            <th scope="col">Machine</th>
            <th scope="col">Channels a socket</th>
            <th scope="col">Speed</th>
            <th scope="col">Ceiling a socket</th>
            <th scope="col">Cores</th>
            <th scope="col">Ceiling a core</th>
            <th scope="col">What to know</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className={r.basis === "counterfactual" ? "bw-ghost" : ""}>
              <th scope="row" className="uc-part">{r.machine}</th>
              <td>{r.channels}</td>
              <td>{r.mts.toLocaleString("en-US")} MT/s</td>
              <td>{r.peakGbps.toFixed(1)} GB/s</td>
              <td>{r.cores}</td>
              <td>{r.gbpsPerCore.toFixed(2)} GB/s</td>
              <td className="uc-why">{r.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {estimates.length > 0 && (
        <>
          <h3>Estimates this twin uses</h3>
          <ul className="mini bw-estimates">
            {estimates.map((e) => (
              <li key={e.name}>
                <code>{e.name}</code> = {e.value}: {e.why}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
