import type { BudgetRow } from "../types";
import { fmtW } from "../ports";

const supplies = (r: BudgetRow) =>
  `${r.internalSupplies} internal` +
  (r.shelfSupplies ? ` + ${r.shelfSupplies} in an ${r.shelf} shelf` : "");

// Dell's PoE budget table for the N2248PX-ON as printed, with the sum that
// reproduces each row and whether the row was read today. Every figure is
// served by the backend (app/budget.py).
export function BudgetTable({ rows }: { rows: BudgetRow[] }) {
  return (
    <div className="budget-scroll">
      <table className="builds-table dell-budget-table">
        <thead>
          <tr>
            <th>Supplies</th>
            <th>Circuit</th>
            <th>Dell's PoE budget</th>
            <th className="note">The sum behind it</th>
            <th className="note">Where the row is from</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={`${r.internalSupplies}-${r.line}-${r.shelfSupplies}`}>
              <td>{supplies(r)}</td>
              <td>{r.lineRange}</td>
              <td className="budget-w">{fmtW(r.dellW)}</td>
              <td className="note">{r.arithmetic}</td>
              <td className="note">
                {r.readToday ? `Dell's Getting Started Guide, ${r.provenance}` : r.provenance}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
