import type { FabricRegion } from "../types";

// TI-063: one leaf and its pod outlined on the fabric map, with the number of
// endpoints behind it. Drawn in the anatomy's units plus the map's margin.
export function LeafOutline({
  regions,
  ids,
  label,
  margin,
}: {
  regions: FabricRegion[];
  ids: string[];
  label: string;
  margin: number;
}) {
  const marked = regions.filter((r) => ids.includes(r.id));
  if (marked.length === 0) return null;
  const x0 = Math.min(...marked.map((r) => r.x)) + margin - 0.7;
  const y0 = Math.min(...marked.map((r) => r.y)) + margin - 0.7;
  const x1 = Math.max(...marked.map((r) => r.x + r.w)) + margin + 0.7;
  const y1 = Math.max(...marked.map((r) => r.y + r.h)) + margin + 0.7;
  return (
    <g className="rl-outline" pointerEvents="none">
      <rect
        x={x0}
        y={y0}
        width={x1 - x0}
        height={y1 - y0}
        rx={1}
        fill="none"
        stroke="var(--accent)"
        strokeWidth={0.6}
      />
      <text x={x0} y={y1 + 2.4} fill="#e6edf7" fontSize={1.8}>
        {label}
      </text>
    </g>
  );
}
