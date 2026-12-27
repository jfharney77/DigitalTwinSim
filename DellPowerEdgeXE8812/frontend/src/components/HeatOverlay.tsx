import type { PowerOnState, RackRegion } from "../types";
import {
  airChute,
  boardWatts,
  boardsPerRack,
  branchStroke,
  branches,
  downBoards,
  fabricTicks,
  islandRings,
  maxRise,
  riseTint,
  standsFor,
} from "../heatGlyphs";

// Where the heat goes, on the rack itself (DCI-221). Drawn in RackView's
// overlay slot, in anatomy units shifted by its margin; it changes per step
// and does not animate. The branch's width is a line along its middle, so the
// widest stroke covers neither the NVLink switch above nor the board below.

const BADGE = "#7fe0c0";
const INK = "#eef3fa";

export function HeatOverlay({
  regions,
  state,
  trace,
  margin,
}: {
  regions: RackRegion[];
  state: PowerOnState | null;
  trace: PowerOnState[];
  margin: number;
}) {
  if (!state) return null;
  const boards = boardsPerRack(trace);
  const maxW = Math.max(0, ...trace.map((s) => boardWatts(s, boards)));
  const stroke = branchStroke(boardWatts(state, boards), maxW);
  const tint = riseTint(state.coolantRiseC, maxRise(trace));
  const down = downBoards(state);
  const rings = islandRings(regions, state.domainsFused).filter((g) => !down.includes(g.board));
  const badge = standsFor(regions, boards);
  const air = airChute(state.airWatts, state.itWatts);
  // The vent sits in the free band under the plant, at the rack's foot.
  const vent = { x: 8 + margin, y: 85.3 + margin, w: 9, h: 2.4 };

  return (
    <g pointerEvents="none" className="heat-overlay">
      {stroke > 0 &&
        branches(regions).filter(({ board }) => !down.includes(board)).map(({ board, region: r }) => {
          const cx = r.x + margin + r.w / 2;
          const cy = r.y + margin + r.h / 2;
          const textW = r.label.length * 0.62 * 1.4 + 2;
          return (
            <g key={board} data-branch={board}>
              <line
                x1={r.x + margin}
                x2={r.x + margin + r.w}
                y1={cy}
                y2={cy}
                stroke={tint}
                strokeWidth={stroke}
              />
              <rect x={cx - textW / 2} y={r.y + margin + 0.5} width={textW} height={r.h - 1} rx={0.6} fill="#0d1420" />
              <text x={cx} y={cy + 0.5} textAnchor="middle" fontSize={1.4} fill={INK}>
                {r.label}
              </text>
            </g>
          );
        })}
      {rings.map((g) => (
        <rect
          key={g.board}
          data-island={g.board}
          x={g.x + margin}
          y={g.y + margin}
          width={g.w}
          height={g.h}
          rx={1.6}
          fill="none"
          stroke={BADGE}
          strokeWidth={0.45}
        />
      ))}
      {rings.length > 0 && badge && (
        <text x={50 + margin} y={87.6 + margin} textAnchor="middle" fontSize={1.6} fill={BADGE}>
          {down.length > 0
            ? `${state.domainsFused} of ${boards} NVL4 domains in service, one drawn board out`
            : `${badge}: ${rings.length} drawn boards stand for ${boards} NVL4 domains`}
        </text>
      )}
      {fabricTicks(
        regions.filter((r) => !down.some((b) => r.id === `nic-${b}`)),
        state.fabricUp,
      ).map((t) => (
        <line
          key={t.y}
          x1={t.x1 + margin}
          x2={t.x2 + margin}
          y1={t.y + margin}
          y2={t.y + margin}
          stroke={BADGE}
          strokeWidth={0.6}
        />
      ))}
      <g className="air-chute" data-fill={air}>
        <rect x={vent.x} y={vent.y} width={vent.w} height={vent.h} fill="none" stroke="#8494aa" strokeWidth={0.25} />
        <rect x={vent.x} y={vent.y} width={vent.w * air} height={vent.h} fill="#8494aa" />
        <text x={vent.x + vent.w + 1} y={vent.y + 1.8} fontSize={1.6} fill="#8494aa">
          <tspan textDecoration="line-through">air</tspan>
          {`: ${state.airWatts} W`}
        </text>
      </g>
    </g>
  );
}
