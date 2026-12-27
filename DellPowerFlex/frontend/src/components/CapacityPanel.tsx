import { missingText, segments, units } from "../capacityBar";
import type { Capacity } from "../types";

// TI-132: the pool's raw capacity at the current step, and the fill line past
// which a second node loss cannot be repaired in full. Scenario only.

export function CapacityPanel({ capacity, step }: { capacity: Capacity; step: number }) {
  const row = capacity.steps.find((r) => r.step === step);
  return (
    <section className="cap-panel">
      <h3>Where the pool's raw capacity is</h3>
      {row ? (
        <>
          <div
            className="cap-bar"
            role="img"
            aria-label={segments(row, capacity.poolNodes)
              .map((s) => `${s.label} ${units(s.units)}`)
              .join(", ")}
          >
            {segments(row, capacity.poolNodes)
              .filter((s) => s.units > 0)
              .map((s) => (
                <span key={s.key} className={`cap-${s.key}`} style={{ width: `${s.percent}%` }} />
              ))}
          </div>
          <ul className="cap-key">
            {segments(row, capacity.poolNodes).map((s) => (
              <li key={s.key} data-segment={s.key}>
                <span className={`cap-swatch cap-${s.key}`} />
                {s.label}: {units(s.units)}
              </li>
            ))}
          </ul>
          <p className="cap-missing">{missingText(row)}</p>
        </>
      ) : (
        <p className="cap-missing">The pool is not formed yet.</p>
      )}
      <table className="cap-table">
        <caption>Highest fill at which a second loss is still repaired in full</caption>
        <tbody>
          {capacity.thresholds.map((t) => (
            <tr key={t.nodes}>
              <th scope="row">{t.nodes} nodes</th>
              <td>{t.percent}% of usable</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mini">{capacity.note}</p>
    </section>
  );
}
