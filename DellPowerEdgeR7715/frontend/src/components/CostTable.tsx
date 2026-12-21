import type { Basis, PartCost } from "../types";
import { usd } from "../licenceCurve";

// Every processor at the reader's licence, cheapest per unit of work first.
export function CostTable({ rows, basis, licence }: { rows: PartCost[]; basis: Basis; licence: number }) {
  const sorted = [...rows].sort((a, b) => a.costPerWork - b.costPerWork);
  const ghz = basis.workUnit === "core-GHz";
  return (
    <section className="an-panel cost-table-card">
      <h2 className="grid-title">
        All eighteen processors at {usd(licence).replace(/\.00$/, "")} a core a year
      </h2>
      <div className="cost-table-scroll">
        <table className="cost-table">
          <thead>
            <tr>
              <th scope="col">Processor</th>
              <th scope="col">Cores</th>
              <th scope="col">Watts</th>
              <th scope="col">{ghz ? "All-core GHz (AMD)" : "Per-core rate (estimate)"}</th>
              <th scope="col">Hardware</th>
              <th scope="col">Licences a year</th>
              <th scope="col">Cost a year</th>
              <th scope="col">Per {basis.workUnit}</th>
              <th scope="col">Default heat sink</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.id} className={r.best ? "cost-best" : undefined}>
                <th scope="row">
                  {r.model}
                  {r.best ? " (cheapest)" : ""}
                </th>
                <td>{r.cores}</td>
                <td>{r.tdpW}</td>
                <td>{ghz ? r.rate : r.rate.toFixed(3)}</td>
                <td>{usd(r.hardwareUsd)}</td>
                <td>{usd(r.licenceYearUsd)}</td>
                <td>{usd(r.costYearUsd)}</td>
                <td>{usd(r.costPerWork)}</td>
                <td>{r.fitsDefaultHeatsink ? "fits" : "over 240 W"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mini">
        Rate: {basis.rate}. Hardware: {basis.hardware}.
      </p>
      <ul className="mini basis-list">
        {basis.estimates.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </section>
  );
}
