import { useState } from "react";
import type { PolicyCost } from "../types";

// Two rates the reader sets, times what one fault of each kind costs each
// option. The per-fault costs come from the backend's two stories; no failure
// rate is the twin's data.
export function FaultPlanner({ policies }: { policies: PolicyCost[] }) {
  const [dimm, setDimm] = useState("1");
  const [psu, setPsu] = useState("1");
  const rate = (s: string) => Math.max(0, Number(s) || 0);
  const num = (n: number) => String(Math.round(n * 100) / 100);
  return (
    <section className="an-card svc-checks svc-planner">
      <h2>A year of 100 servers, at your fault rates</h2>
      <p className="svc-rates">
        <label>
          Your DIMM faults per 100 servers per year{" "}
          <input type="number" min={0} step={1} value={dimm} onChange={(e) => setDimm(e.target.value)} />
        </label>
        <label>
          Your PSU faults per 100 servers per year{" "}
          <input type="number" min={0} step={1} value={psu} onChange={(e) => setPsu(e.target.value)} />
        </label>
      </p>
      <table className="an-table">
        <thead>
          <tr>
            <th>Option</th>
            <th>Hot-aisle entries per year</th>
            <th>Downtime minutes per year</th>
          </tr>
        </thead>
        <tbody>
          {policies.map((p) => (
            <tr key={p.id} data-policy={p.id}>
              <td>{p.name}</td>
              <td>{num(rate(dimm) * p.dimmEntries + rate(psu) * p.psuEntries)}</td>
              <td>{num(rate(dimm) * p.dimmDowntimeMinutes + rate(psu) * p.psuDowntimeMinutes)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">
        The fields start at 1 and 1. They are yours to set, not measured
        failure rates. Install day is not counted. Minutes are this twin&apos;s
        estimates.
      </p>
    </section>
  );
}
