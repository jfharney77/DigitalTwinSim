import type { ConfigCheck, EnergyBalance } from "../types";

const BUILD: Record<ConfigCheck["build"], string> = {
  "rear-io": "Rear-I/O",
  "cold-aisle": "Cold-aisle-service",
};

function ask(c: ConfigCheck): string {
  const parts = [BUILD[c.build]];
  if (c.cma) parts.push("with a cable management arm");
  if (c.rearCableWithoutBlindMate) parts.push("with a rear cable that does not blind-mate");
  if (!c.cma && !c.rearCableWithoutBlindMate) parts.push("as ordered");
  return parts.join(" ");
}

export function ChecksTable({ checks, balance }: { checks: ConfigCheck[]; balance: EnergyBalance | null }) {
  return (
    <section className="an-card svc-checks">
      <h2>What Dell&apos;s rail article allows</h2>
      <table className="an-table">
        <thead>
          <tr>
            <th>Asked for</th>
            <th>Allowed</th>
            <th>Why</th>
          </tr>
        </thead>
        <tbody>
          {checks.map((c) => (
            <tr key={c.id}>
              <td>{ask(c)}</td>
              <td>{c.allowed ? "yes" : "no: refused"}</td>
              <td>{c.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {balance && (
        <p className="mini svc-balance">
          Exhaust from the energy balance: {balance.inletC.toFixed(0)} °C + {balance.powerW.toFixed(0)} W / (
          {balance.rhoCp.toFixed(0)} J/(m³ K) × {balance.airflowM3S.toFixed(4)} m³/s, that is{" "}
          {balance.airflowCfm.toFixed(0)} CFM) = {balance.exhaustC.toFixed(1)} °C. Power and airflow are
          illustrative, not Dell figures.
        </p>
      )}
    </section>
  );
}
