import type { MonitorId, MonitorInfo } from "../types";

// One stacked bar per monitor: the rated maximum cut into the typical screen,
// the power each Thunderbolt port can pass on, and what is left. The backend
// computes the parts (monitors.power_split) so they sum to the maximum.

const PART_COLOR: Record<string, string> = {
  screen: "#7aa6d0",
  "tb-up": "#c9a94f",
  "tb-down": "#a07ac9",
  rest: "#4a5568",
};

export function PowerSplit({ monitors, current }: { monitors: MonitorInfo[]; current: MonitorId }) {
  if (monitors.length === 0) return null;
  const top = Math.max(...monitors.map((m) => m.maxWatts));
  return (
    <div className="an-panel power-split">
      <h2>What the maximum is made of</h2>
      {monitors.map((m) => (
        <div key={m.id} className={m.id === current ? "split-row current" : "split-row"}>
          <div className="stat">
            <span>{m.short}</span>
            <span>
              {m.maxWatts} W max · {m.maxOverTypical} × typical
            </span>
          </div>
          <div
            className="split-bar"
            role="img"
            aria-label={`${m.short}: ${m.powerSplit.map((p) => `${p.label} ${p.watts} W`).join(", ")}`}
            style={{ width: `${(100 * m.maxWatts) / top}%` }}
          >
            {m.powerSplit
              .filter((p) => p.watts > 0)
              .map((p) => (
                <span key={p.id} style={{ flexGrow: p.watts, background: PART_COLOR[p.id] }} />
              ))}
          </div>
          <div className="mini">
            {m.powerSplit.map((p) => (
              <span key={p.id} className="split-key">
                <i style={{ background: PART_COLOR[p.id] }} />
                {p.label} {p.watts} W
              </span>
            ))}
          </div>
          <div className="mini">
            {m.maxLessPassedOnWatts} W left after the Thunderbolt ports · typical screen {m.wattsPerMegapixel} W
            per megapixel
          </div>
        </div>
      ))}
      <div className="mini" style={{ marginTop: 8 }}>
        Port figures are ceilings. Neither monitor's sources say how the rest of
        the maximum splits between full brightness, the USB ports and conversion
        loss.
      </div>
    </div>
  );
}
