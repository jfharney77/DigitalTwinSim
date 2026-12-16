import type { SupplyBar } from "../gridBars";
import { watts } from "../gridBars";

// One supply's rating drawn inside its bay (DCI-241): a bar filled to the
// rating, with the part a low line takes away hatched above the notch. Grid A
// has a solid outline and grid B a dashed one.

const TOP = 3.6; // below the bay's label
const FOOT = 0.9;
const BAR_X = 1.1;
const BAR_W = 2;
const TEXT_X = 6.5;

export function SupplyBarGlyph({
  bar,
  x,
  y,
  h,
  barFill,
  textFill,
  failedFill,
}: {
  bar: SupplyBar;
  x: number;
  y: number;
  h: number;
  barFill: string;
  textFill: string;
  failedFill: string;
}) {
  const barH = h - TOP - FOOT;
  const top = y + TOP;
  const px = (w: number) => (w / bar.fullW) * barH;
  const lost = px(bar.fullW - bar.ratedW);
  const bx = x + BAR_X;
  return (
    <g className="supply-bar" aria-hidden="true" pointerEvents="none">
      <rect x={bx} y={top} width={BAR_W} height={barH} fill="#0d1420" />
      {bar.liveW > 0 && (
        <rect
          x={bx}
          y={top + barH - px(bar.liveW)}
          width={BAR_W}
          height={px(bar.liveW)}
          fill={barFill}
        />
      )}
      {lost > 0 && (
        <g className="supply-notch" stroke="#c9d4e3" strokeWidth={0.18}>
          {[0, 1, 2].map((i) => (
            <line
              key={i}
              x1={bx + (i * BAR_W) / 3}
              x2={bx + ((i + 1) * BAR_W) / 3}
              y1={top + lost}
              y2={top}
            />
          ))}
          <line x1={bx - 0.5} x2={bx + BAR_W + 0.5} y1={top + lost} y2={top + lost} strokeWidth={0.25} />
        </g>
      )}
      <rect
        x={bx}
        y={top}
        width={BAR_W}
        height={barH}
        fill="none"
        stroke="#c9d4e3"
        strokeWidth={0.22}
        strokeDasharray={bar.grid === "B" ? "0.7 0.5" : undefined}
      />
      <text x={x + TEXT_X} y={top + 3.2} textAnchor="middle" fontSize={1.5} fill={bar.failed ? failedFill : textFill}>
        {bar.failed ? "FAILED" : watts(bar.ratedW)}
      </text>
      <text x={x + TEXT_X} y={top + 6} textAnchor="middle" fontSize={1.5} fill={textFill}>
        Grid {bar.grid}
      </text>
    </g>
  );
}
