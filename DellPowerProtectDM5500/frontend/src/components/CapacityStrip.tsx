import type { CapacityState } from "../types";
import { MAX_RAW_TB, capacityBars } from "../slots";

// The three capacities and the backups stored, on one scale: the raw
// terabytes of the largest build. Only the licensed bar can be used.
export function CapacityStrip({ state }: { state: CapacityState }) {
  const bars = capacityBars(state);
  const text = bars.map((b) => `${b.label} ${b.tb} terabytes`).join(", ");
  return (
    <figure className="capacity-strip">
      <div role="img" aria-label={`${text}. Full scale ${MAX_RAW_TB} terabytes.`}>
        {bars.map((b) => (
          <div className={`cap-row cap-${b.id}`} key={b.id}>
            <span className="cap-label">{b.label}</span>
            <span className="cap-track">
              <span className="cap-fill" style={{ width: `${100 * b.share}%` }} />
            </span>
            <span className="cap-value">{b.tb} TB</span>
          </div>
        ))}
      </div>
    </figure>
  );
}
