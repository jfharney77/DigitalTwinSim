import type { OutageState } from "../types";

// The six sessions' paths to their resources, one row each. A lease is a
// solid line with the seconds it has left; a path held open by the bypass
// rule is a red line; a closed path is broken. No box around any of it: this
// map still has no shape that could read as a perimeter.

const ROW = 4.4;
const WIDTH = 100;

export function SessionEdges({ state }: { state: OutageState }) {
  const height = state.edges.length * ROW + 1;
  const summary =
    `${state.sessionsLive} sessions on a live grant, ` +
    `${state.sessionsOnRule} held open by the bypass rule`;
  return (
    <svg
      className="session-edges"
      viewBox={`0 0 ${WIDTH} ${height}`}
      role="img"
      aria-label={summary}
    >
      <rect x={0} y={0} width={WIDTH} height={height} fill="#0d1420" />
      {state.edges.map((e, i) => {
        const y = i * ROW + ROW / 2 + 0.5;
        const colour =
          e.via === "lease" ? "var(--accent)" : e.via === "rule" ? "#d98b8b" : "#5a6880";
        const note =
          e.via === "lease"
            ? `lease, ${e.secondsLeft} s left`
            : e.via === "rule"
              ? "bypass rule, no expiry"
              : "closed";
        return (
          <g key={e.id} data-via={e.via}>
            <text x={2} y={y + 0.7} fill={e.intruder ? "#d98b8b" : "#c4d0e0"} fontSize={2.1}>
              {e.label}
            </text>
            {e.via === "closed" ? (
              <g stroke={colour} strokeWidth={0.35}>
                <line x1={22} y1={y} x2={38} y2={y} strokeDasharray="1.2 1.2" />
                <line x1={55} y1={y} x2={71} y2={y} strokeDasharray="1.2 1.2" />
              </g>
            ) : (
              <line x1={22} y1={y} x2={71} y2={y} stroke={colour} strokeWidth={0.55} />
            )}
            <circle cx={22} cy={y} r={0.7} fill={colour} />
            <circle cx={71} cy={y} r={0.7} fill={colour} />
            <text x={74} y={y + 0.7} fill={e.via === "closed" ? "#8494aa" : colour} fontSize={2.1}>
              {note}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
