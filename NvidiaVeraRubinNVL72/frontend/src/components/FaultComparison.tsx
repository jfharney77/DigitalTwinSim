import type { FaultRow } from "../types";

// The midplane-fault scenario's side-by-side: the two faults under both
// designs. Every figure is the backend's (app/scenarios.py, comparison()).
export function FaultComparison({ rows, note }: { rows: FaultRow[]; note?: string }) {
  return (
    <section className="fault-compare">
      <h3>Two faults, two designs</h3>
      <div className="fault-compare-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Fault and tray</th>
              <th scope="col">Hands-on</th>
              <th scope="col">Joins disturbed</th>
              <th scope="col">Liquid joins opened</th>
              <th scope="col">Spare part</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={`${r.fault}-${r.design}`} data-fault={r.fault} data-design={r.design}>
                <th scope="row">
                  {r.faultLabel}, {r.designLabel}
                </th>
                <td>{r.handsOnSeconds} s</td>
                <td>{r.joinsText}</td>
                <td>{r.liquidJoinsOpened}</td>
                <td>{r.spare}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {note && <p className="mini">{note}</p>}
    </section>
  );
}
