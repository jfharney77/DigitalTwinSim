import { kindActiveFills, kindStyles } from "@twinsim/twin-ui";
import { axis, scale, steps, type Segment } from "../staircase";
import type { PowerOnState, RegionKind } from "../types";

// DCI-236: the engine's temperature chain drawn beside the map. It is its own
// SVG, not a layer in BoxView, so the map's pan, zoom and tour framing are
// untouched. Transitions live in styles.css and stop under reduced motion.

const KINDS: readonly RegionKind[] = ["ambient", "exchanger", "coldplate", "soc"];
const STYLE = kindStyles(KINDS);
const ACTIVE = kindActiveFills(KINDS);

const W = 320;
const TOP = 12;
const PLOT_H = 330;
const LEFT = 12;
const COL = (W - 2 * LEFT) / 5;
const FLOOR = TOP + PLOT_H;
const H = FLOOR + 44;
const MIN_GAP = 4; // a thin margin stays visible; its value is written beside it

function valueText(s: Segment, state: PowerOnState): string {
  if (s.id === "outside") return `${state.ambientC} °C`;
  if (s.id === "lump") return `${state.siliconC} °C`;
  return `${s.heightK.toFixed(1)} K`;
}

export function TemperatureStaircase({
  state,
  trace,
  hoverRegion,
  onHoverRegion,
}: {
  state: PowerOnState;
  trace: PowerOnState[];
  hoverRegion: string | null;
  onHoverRegion: (id: string | null) => void;
}) {
  const { minC, maxC } = axis(trace, state);
  const y0 = scale(minC, maxC, PLOT_H);
  const y = (c: number) => TOP + y0(c);
  const segments = steps(state, minC);
  const lump = state.pumpPercent === 0;
  const limitY = y(state.limitC);
  const over = state.headroomC < 0;
  const summary = lump
    ? `Pump off: board, plate and coolant are all at ${state.siliconC} °C, ${state.headroomC.toFixed(1)} K below the limit.`
    : `Outside air at ${state.ambientC} °C, then ${segments
        .slice(1, 4)
        .map((s) => `${s.label.toLowerCase()} ${s.heightK.toFixed(1)} K`)
        .join(", ")}: silicon at ${state.siliconC} °C, ${Math.abs(state.headroomC).toFixed(1)} K ${
        over ? "over" : "below"
      } the limit.`;

  return (
    <figure className="stairs">
      <figcaption>From the weather to the silicon</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
        <defs>
          <pattern id="stairs-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke={STYLE.soc.stroke} strokeWidth="2" />
          </pattern>
        </defs>
        <rect x="0.5" y="0.5" width={W - 1} height={H - 1} rx="5" fill="#0d1420" stroke="#1f2935" />
        {segments.map((s, i) => {
          const gap = s.id === "headroom";
          const x = LEFT + (gap ? 4 : i) * COL;
          const w = s.id === "lump" ? 4 * COL : COL;
          const a = y(s.fromC);
          const b = y(s.fromC + s.heightK);
          const h = Math.max(Math.abs(a - b), gap ? MIN_GAP : 1.5);
          const top = gap && !over ? Math.max(a, b) - h : Math.min(a, b);
          const lit = hoverRegion !== null && s.regions.includes(hoverRegion);
          // Values hang under a raised step and stand on the base step.
          const base = s.id === "outside" || s.id === "lump";
          const valueY = base ? top - 6 : top + h + 14;
          const mid = x + w / 2;
          return (
            <g
              key={s.id}
              data-step={s.id}
              onMouseEnter={() => onHoverRegion(s.regions[0])}
              onMouseLeave={() => onHoverRegion(null)}
            >
              <rect
                className="stairs-block"
                x={x}
                width={w}
                style={{ y: `${top}px`, height: `${h}px` } as React.CSSProperties}
                fill={gap ? "url(#stairs-hatch)" : lit ? ACTIVE[s.kind] : STYLE[s.kind].fill}
                stroke={lit ? "var(--accent)" : STYLE[s.kind].stroke}
                strokeWidth={lit ? 2 : 1}
              />
              <text
                className="stairs-text"
                x={mid}
                style={{ transform: `translateY(${valueY}px)` }}
                textAnchor="middle"
                fontSize="12"
                fill="#e6edf6"
              >
                {valueText(s, state)}
              </text>
              {s.id === "loop" && (
                <text
                  className="stairs-text"
                  x={mid}
                  style={{ transform: `translateY(${h >= 34 ? top + h / 2 : valueY + 15}px)` }}
                  textAnchor="middle"
                  fontSize="11"
                  fill="#e6edf6"
                >
                  <tspan x={mid}>pump</tspan>
                  <tspan x={mid} dy="13">{` ${state.pumpPercent}%`}</tspan>
                </text>
              )}
              <text x={mid} y={H - 8} textAnchor="middle" fontSize="11.5" fill="#aab8ca">
                {s.label}
              </text>
            </g>
          );
        })}
        <line x1={LEFT} x2={W - LEFT} y1={limitY} y2={limitY} stroke="#e6edf6" strokeWidth="1.2" strokeDasharray="5 4" />
        <text x={LEFT} y={limitY + 14} fontSize="12" fill="#e6edf6">
          {state.limitC} °C limit
        </text>
      </svg>
      <p className="mini stairs-note">
        {summary} Temperatures are this twin's estimates.
      </p>
    </figure>
  );
}
