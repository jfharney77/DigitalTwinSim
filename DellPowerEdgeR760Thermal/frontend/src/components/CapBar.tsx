import type { CapBudget, CapSegment } from "../powerCap";

// What the cap is spent on (TI-104): one stacked bar of this tick's wall
// watts, with the watts written out underneath so colour is never the only
// way to read it.
const COLORS: Record<CapSegment["id"], string> = {
  cpu: "#e07b28",
  gpu: "#8b6fc9",
  fans: "#2596be",
  rest: "#7d8a99",
  loss: "#b5544d",
  unused: "transparent",
};

export function CapBar({ budget, plain }: { budget: CapBudget; plain: boolean }) {
  const over = budget.overW >= 0.5;
  const title = over
    ? `${budget.wallW.toFixed(0)} W drawn, ${budget.overW.toFixed(0)} W over the ${budget.capW} W cap`
    : `${budget.wallW.toFixed(0)} W of the ${budget.capW} W cap`;
  return (
    <div className="cap-budget" data-over={over ? "true" : "false"}>
      <div className="stat">
        <span>{plain ? "where the limit goes" : "what the cap is spent on"}</span>
        <span>{title}</span>
      </div>
      <div className="cap-bar" role="img" aria-label={`${title}: ${budget.segments.map((s) => `${s.label} ${s.watts.toFixed(0)} W`).join(", ")}`}>
        {budget.segments.map((s) => (
          <span
            key={s.id}
            data-segment={s.id}
            style={{ width: `${100 * s.share}%`, background: COLORS[s.id] }}
          />
        ))}
        {over && <i style={{ left: `${100 * budget.capAtShare}%` }} />}
      </div>
      <div className="mini cap-legend">
        {budget.segments.map((s) => (
          <span key={s.id}>
            <b style={{ background: COLORS[s.id] }} />
            {s.label} {s.watts.toFixed(0)} W
          </span>
        ))}
      </div>
    </div>
  );
}
