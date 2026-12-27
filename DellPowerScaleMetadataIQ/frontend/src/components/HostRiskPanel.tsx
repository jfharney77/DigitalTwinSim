import type { HostRisk, HostRiskRow } from "../types";

// What the index host needs and what losing it costs (DCI-245). Every number
// comes from backend/app/indexhost.py; this file only formats.

const num = (x: number) => x.toLocaleString("en-US");

function show(x: number, unit: HostRiskRow["unit"]): string {
  if (unit === "minutes") return `${num(x)} min`;
  if (unit === "count") return num(x);
  if (x >= 1e12)
    return `${(x / 1e12).toLocaleString("en-US", { maximumFractionDigits: 2 })} TB`;
  return `${num(Math.round(x / 1e9))} GB`;
}

export function HostRiskPanel({ risk }: { risk: HostRisk }) {
  return (
    <div className="host-risk">
      <h3>What this index needs, and what losing its host costs</h3>
      <p className="mini">{risk.note}</p>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{num(risk.documents / 1e6)} million documents</th>
            <th>at {num(risk.bytesPerDocumentLow)} bytes each</th>
            <th>at {num(risk.bytesPerDocumentUsed)} bytes each</th>
            <th>at {num(risk.bytesPerDocumentHigh)} bytes each</th>
            <th>How it is worked out</th>
          </tr>
        </thead>
        <tbody>
          {risk.rows.map((r) => (
            <tr key={r.id}>
              <td>{r.label}</td>
              <td>{show(r.low, r.unit)}</td>
              <td>{show(r.used, r.unit)}</td>
              <td>{show(r.high, r.unit)}</td>
              <td>{r.basis}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <a className="sizing-link" href="#usecases/sizing">
        Change the assumptions in the sizing planner
      </a>
    </div>
  );
}
