import type { Ledger } from "../types";

const num = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: 1 });

/** The sum this machine's act keeps. The rows add to the total on every step. */
export function LedgerPanel({ ledger }: { ledger: Ledger | null | undefined }) {
  if (!ledger) return null;
  const max = Math.max(ledger.total, ...ledger.rows.map((r) => r.value), 1);
  return (
    <section className="an-panel ledger" aria-label={ledger.title}>
      <h2>{ledger.title}</h2>
      <table>
        <tbody>
          {ledger.rows.map((r) => (
            <tr key={r.label}>
              <th scope="row">
                {r.label}
                {r.note && <span className="mini">{r.note}</span>}
              </th>
              <td className="ledger-bar" aria-hidden="true">
                <span style={{ width: `${(100 * r.value) / max}%` }} />
              </td>
              <td className="ledger-num">
                {num(r.value)} {ledger.unit}
              </td>
            </tr>
          ))}
          <tr className="ledger-total">
            <th scope="row">{ledger.totalLabel}</th>
            <td />
            <td className="ledger-num">
              {num(ledger.total)} {ledger.unit}
            </td>
          </tr>
        </tbody>
      </table>
      <p className="mini">
        {ledger.basis === "arithmetic"
          ? "Worked out from the machine's own counts."
          : "Typical values chosen for this twin, not measurements."}
      </p>
    </section>
  );
}
