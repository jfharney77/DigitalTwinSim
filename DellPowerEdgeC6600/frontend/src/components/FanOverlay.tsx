import type { PowerOnState } from "../types";
import {
  SLED_COLOURS,
  airLossOnStep,
  requestTicks,
  setBy,
  sledList,
  supplyFill,
  tickLabels,
  winnerCost,
} from "../fanGlyphs";

// The one shared thing a neighbour can move (DCI-196): the fans. A bar in the
// empty band beside the chassis board carries one request tick per sled, the
// winner ringed; a thin bar by the supplies runs to two supplies with a dashed
// line at one. All in drawing units (anatomy plus ChassisView's margin), on
// the map's dark backdrop in both themes.

const BAR = { x: 33, y: 5.2, w: 34, h: 1.2 };
const DIM = "#8494aa";
const BRIGHT = "#cfd9e8";
const WARN = "#f2b457";

export interface LaneBox {
  sled: number;
  y: number;
  h: number;
}

export function FanOverlay({
  state,
  previous,
  lanes,
  margin,
}: {
  state: PowerOnState;
  previous?: PowerOnState | null;
  lanes: LaneBox[];
  margin: number;
}) {
  const ticks = requestTicks(state, BAR);
  const cost = winnerCost(state);
  const loss = airLossOnStep(previous, state);
  // The supply bar: the gap between PSU 2 and the distribution board.
  const sx = 36.5 + margin;
  const sy = 10 + margin;
  const sh = 43;
  const fill = sh * supplyFill(state);
  return (
    <g pointerEvents="none" className="fan-overlay">
      {lanes.map((l) => (
        <rect
          key={l.sled}
          x={margin + 0.4}
          y={l.y + margin}
          width={0.6}
          height={l.h}
          fill={SLED_COLOURS[l.sled - 1]}
        />
      ))}

      <text x={BAR.x} y={3.6} fontSize={1.6} fill={BRIGHT}>
        {setBy(state)}
      </text>
      <rect x={BAR.x} y={BAR.y} width={BAR.w} height={BAR.h} fill="#111a28" stroke="#3a4a63" strokeWidth={0.15} />
      <rect x={BAR.x} y={BAR.y} width={(BAR.w * state.fanPercent) / 100} height={BAR.h} fill="#33567f" />
      {ticks.map((t) => (
        <g key={t.sled}>
          <line
            x1={t.x}
            x2={t.x}
            y1={BAR.y - 0.6}
            y2={BAR.y + BAR.h + 0.6}
            stroke={SLED_COLOURS[t.sled - 1]}
            strokeWidth={0.45}
          />
          {t.winner && (
            <circle cx={t.x} cy={BAR.y + BAR.h / 2} r={1.35} fill="none" stroke={BRIGHT} strokeWidth={0.3} />
          )}
        </g>
      ))}
      {tickLabels(ticks).map((l) => (
        <text key={l.text} x={l.x} y={8.6} textAnchor="middle" fontSize={1.3} fill={DIM}>
          {l.text}
        </text>
      ))}
      <text x={BAR.x + BAR.w + 3} y={4.2} fontSize={1.6} fill={BRIGHT}>
        {cost.label}
      </text>
      <text x={BAR.x + BAR.w + 3} y={6.4} fontSize={1.3} fill={DIM}>
        in this twin's fan rule;
      </text>
      <text x={BAR.x + BAR.w + 3} y={8.2} fontSize={1.3} fill={DIM}>
        fan watts are illustrative
      </text>

      <rect x={sx} y={sy} width={0.8} height={sh} fill="#111a28" />
      <rect x={sx} y={sy + sh - fill} width={0.8} height={fill} fill="#6fb7ff" />
      <line
        x1={sx - 0.9}
        x2={sx + 1.7}
        y1={sy + sh / 2}
        y2={sy + sh / 2}
        stroke={BRIGHT}
        strokeWidth={0.45}
        strokeDasharray="0.8 0.3"
      />
      <text x={sx + 0.4} y={58.4} textAnchor="middle" fontSize={1.4} fill={DIM}>
        {`Wall ${state.powerWatts.toLocaleString("en-US")} W of one ${state.supplyWatts.toLocaleString("en-US")} W supply (${state.supplyLoadPercent} %), dashed line = one supply`}
      </text>

      {loss && (
        <g className="air-loss">
          {lanes
            .filter((l) => loss.sleds.includes(l.sled))
            .map((l) => {
              const cx = 14.5 + margin;
              const cy = l.y + margin + l.h / 2;
              return (
                <path
                  key={l.sled}
                  data-chevron={l.sled}
                  d={`M ${cx - 0.9} ${cy - 0.6} L ${cx} ${cy + 0.5} L ${cx + 0.9} ${cy - 0.6}`}
                  fill="none"
                  stroke={WARN}
                  strokeWidth={0.45}
                />
              );
            })}
          <text x={BAR.x} y={10.9} fontSize={1.5} fill={WARN}>
            {`Fans slowed under ${sledList(loss.sleds)}: the counter counts draw, not air`}
          </text>
        </g>
      )}
    </g>
  );
}
