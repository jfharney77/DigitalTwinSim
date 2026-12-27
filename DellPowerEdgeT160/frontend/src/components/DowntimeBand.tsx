// DCI-231. The builds table's small version of the map's downtime band.
import { downtimeCells } from "../exposedGlyphs";
import type { CellKind } from "../exposedGlyphs";

export const EXPOSED_RED = "#ff6b5e";

export const CELL_FILL: Record<CellKind, React.SVGProps<SVGRectElement>> = {
  unplanned: { fill: EXPOSED_RED },
  planned: { fill: "#8494aa" },
  ahead: { fill: "none", stroke: "#3a4a6b", strokeWidth: 0.12 },
};

const W = 40;
const H = 3;

export function DowntimeBand({
  planned,
  unplanned,
  total,
}: {
  planned: number;
  unplanned: number;
  // The longest year in the table, so the rows share one scale.
  total: number;
}) {
  return (
    <svg
      className="downtime-mini"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={`${unplanned} hours unplanned, ${planned} hours planned`}
    >
      {downtimeCells(planned, unplanned, total, W)
        .filter((c) => c.kind !== "ahead")
        .map((c) => (
          <rect key={c.x} data-cell={c.kind} x={c.x} y={0} width={c.w} height={H} {...CELL_FILL[c.kind]} />
        ))}
    </svg>
  );
}
