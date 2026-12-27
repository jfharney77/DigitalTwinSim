import type { SimState } from "../types";

// The CDU's three pressure gauges (TI-045), drawn under the loop map when the
// run models the strainer. The gauges are assumed: Dell publishes no pressure
// instrumentation for the C7000. Each dial marks where the run started, so a
// reader can see which needle moved first. Decoration only: the same numbers
// are text in the instruments column.

export const GAUGES_HEIGHT = 17;

const DIALS = [
  { key: "strainerDpKpa", title: "Strainer drop", max: 200 },
  { key: "hxDpKpa", title: "Exchanger and piping drop", max: 100 },
  { key: "pumpHeadKpa", title: "Pump head", max: 300 },
] as const;

export function PressureGauges({
  x, y, w, state, start,
}: {
  x: number;
  y: number;
  w: number;
  state: SimState;
  /** The run's first tick, marked on each dial. */
  start: SimState | null;
}) {
  const gap = 1.5;
  const cell = (w - 2 * gap) / DIALS.length;
  const r = 7.5;
  return (
    <g pointerEvents="none" aria-hidden="true" className="pressure-gauges">
      {DIALS.map((d, i) => {
        const value = state[d.key] ?? 0;
        const first = start?.[d.key] ?? value;
        const left = x + i * (cell + gap);
        const cx = left + 10;
        const cy = y + 12.6;
        const point = (v: number, radius: number) => {
          const a = Math.PI * (1 - Math.max(0, Math.min(1, v / d.max)));
          return [cx + radius * Math.cos(a), cy - radius * Math.sin(a)];
        };
        const [nx, ny] = point(value, r - 0.6);
        const [sx0, sy0] = point(first, r - 1.4);
        const [sx1, sy1] = point(first, r + 1);
        return (
          <g key={d.key} className={`pressure-gauge pressure-gauge-${d.key}`}>
            <rect x={left} y={y} width={cell} height={GAUGES_HEIGHT - 1} rx={0.8}
                  fill="#111a28" stroke="#1f2935" strokeWidth={0.3} />
            <text x={left + 1.2} y={y + 2.4} fontSize={1.6} fontWeight={600} fill="#dbe4ef">
              {d.title}
            </text>
            <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`}
                  fill="none" stroke="#34425a" strokeWidth={1} />
            <line x1={sx0} y1={sy0} x2={sx1} y2={sy1} stroke="#8494aa" strokeWidth={0.35} />
            <line x1={cx} y1={cy} x2={nx} y2={ny} stroke="#f4f7fb" strokeWidth={0.6}
                  strokeLinecap="round" />
            <circle cx={cx} cy={cy} r={0.8} fill="#f4f7fb" />
            <text className="pressure-gauge-value" x={left + cell - 1.2} y={y + 8.4}
                  textAnchor="end" fontSize={2.4} fontWeight={700} fill="#f4f7fb">
              {value.toFixed(0)} kPa
            </text>
            <text x={left + cell - 1.2} y={y + 11.4} textAnchor="end" fontSize={1.5} fill="#8494aa">
              started at {first.toFixed(0)}
            </text>
          </g>
        );
      })}
    </g>
  );
}
