import type { IdeaLedger, IdeaState } from "./types";

const num = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: 2 });

/** The unit after a number: "12%", "12 TB", and a bare number for a count named in the title. */
const withUnit = (n: number, unit: string) => (unit === "%" ? `${num(n)}%` : unit ? `${num(n)} ${unit}` : num(n));

/** The sum this product's idea keeps. The rows add to the total on every step. */
export function LedgerBook({ ledger, heading = "h2" }: { ledger: IdeaLedger; heading?: "h2" | "h3" }) {
  const max = Math.max(ledger.total, ...ledger.rows.map((r) => r.value), 1e-9);
  const Heading = heading;
  return (
    <div className="ledger">
      <Heading>{ledger.title}</Heading>
      <table>
        <tbody>
          {ledger.rows.map((r, i) => (
            <tr key={r.label}>
              <th scope="row">
                <span className="idea-swatch" data-slot={i % 6} aria-hidden="true" />
                {r.label}
                {r.note && <span className="mini">{r.note}</span>}
              </th>
              <td className="ledger-bar" aria-hidden="true">
                <span data-slot={i % 6} style={{ width: `${(100 * r.value) / max}%` }} />
              </td>
              <td className="ledger-num">{withUnit(r.value, ledger.unit)}</td>
            </tr>
          ))}
          <tr className="ledger-total">
            <th scope="row">{ledger.totalLabel}</th>
            <td />
            <td className="ledger-num">{withUnit(ledger.total, ledger.unit)}</td>
          </tr>
        </tbody>
      </table>
      <p className="mini">
        {ledger.basis === "arithmetic"
          ? "Worked out from published counts."
          : "An example with values chosen for this twin, not a measurement."}
      </p>
    </div>
  );
}

/**
 * The ledger over the whole act: one stacked bar per step, each a button that
 * goes there. The bars are as tall as their totals, so a total that holds still
 * looks like one.
 */
export function LedgerStrip({
  trace,
  cursor,
  onCursor,
}: {
  trace: IdeaState[];
  cursor: number;
  onCursor: (step: number) => void;
}) {
  const kept = trace.filter((s) => s.ledger !== null);
  if (kept.length < 2) return null;
  const max = Math.max(...kept.map((s) => s.ledger!.total), 1e-9);
  const first = kept[0].ledger!;
  return (
    <section className="idea-strip" aria-label={`${first.title}, step by step`}>
      <h3>{first.title}, step by step</h3>
      <div className="idea-strip-bars">
        {kept.map((s) => {
          const said = s.ledger!.rows.map((r) => `${r.label} ${withUnit(r.value, s.ledger!.unit)}`).join(", ");
          return (
            <button
              key={s.step}
              type="button"
              className={s.step === cursor ? "idea-bar idea-bar-on" : "idea-bar"}
              aria-current={s.step === cursor ? "step" : undefined}
              aria-label={`${s.label}: ${said}`}
              title={`${s.label}: ${said}`}
              onClick={() => onCursor(s.step)}
            >
              <span className="idea-bar-stack">
                {s.ledger!.rows.map((r, i) =>
                  r.value > 0 ? (
                    <span key={r.label} data-slot={i % 6} style={{ height: `${(100 * r.value) / max}%` }} />
                  ) : null,
                )}
              </span>
              <span className="idea-bar-name">{s.label}</span>
            </button>
          );
        })}
      </div>
      <div className="idea-strip-key">
        {first.rows.map((r, i) => (
          <span key={r.label}>
            <span className="idea-swatch" data-slot={i % 6} aria-hidden="true" />
            {r.label}
          </span>
        ))}
      </div>
    </section>
  );
}
