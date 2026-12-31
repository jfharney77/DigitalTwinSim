import { ToneSwatch } from "./ToneKey";
import type { IdeaColours, IdeaLedger, IdeaState } from "./types";

const num = (n: number) => n.toLocaleString("en-US", { maximumFractionDigits: 2 });

/** The unit after a number: "12%", "12 TB", and a bare number for a count named in the title. */
const withUnit = (n: number, unit: string) => (unit === "%" ? `${num(n)}%` : unit ? `${num(n)} ${unit}` : num(n));

type Colours = IdeaColours | null | undefined;

/** A row's colour: the tone its twin gave it, or its place in the list. */
const paint = (label: string, i: number, colours: Colours) => {
  const tone = colours?.ledger[label];
  return tone ? { "data-tone": tone } : { "data-slot": i % 6 };
};

function Swatch({ label, i, colours }: { label: string; i: number; colours: Colours }) {
  const tone = colours?.ledger[label];
  return tone ? <ToneSwatch tone={tone} /> : <span className="idea-swatch" data-slot={i % 6} aria-hidden="true" />;
}

/** The sum this product's idea keeps. The rows add to the total on every step. */
export function LedgerBook({ ledger, colours, heading = "h2" }: { ledger: IdeaLedger; colours?: Colours; heading?: "h2" | "h3" }) {
  const max = Math.max(ledger.total, ...ledger.rows.map((r) => r.value), 1e-9);
  const Heading = heading;
  return (
    <div className="ledger">
      <Heading>{ledger.title}</Heading>
      <ul>
        {ledger.rows.map((r, i) => (
          <li key={r.label}>
            <span className="ledger-name">
              <Swatch label={r.label} i={i} colours={colours} />
              <span>
                {r.label}
                {r.note && <span className="mini">{r.note}</span>}
              </span>
            </span>
            <span className="ledger-bar" aria-hidden="true">
              {r.value > 0 && <span {...paint(r.label, i, colours)} style={{ width: `${(100 * r.value) / max}%` }} />}
            </span>
            <span className="ledger-num">{withUnit(r.value, ledger.unit)}</span>
          </li>
        ))}
        <li className="ledger-total">
          <span className="ledger-name">{ledger.totalLabel}</span>
          <span className="ledger-num">{withUnit(ledger.total, ledger.unit)}</span>
        </li>
      </ul>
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
  colours,
  cursor,
  onCursor,
}: {
  trace: IdeaState[];
  colours?: Colours;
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
                    <span key={r.label} {...paint(r.label, i, colours)} style={{ height: `${(100 * r.value) / max}%` }} />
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
            <Swatch label={r.label} i={i} colours={colours} />
            {r.label}
          </span>
        ))}
      </div>
    </section>
  );
}
