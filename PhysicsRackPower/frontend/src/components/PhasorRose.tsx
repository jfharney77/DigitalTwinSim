import { useId } from "react";
import type { Phase } from "../types";
import { PHASE_COLOR } from "./RackView";

// The three phase currents as arrows 120° apart, laid tip to tail. Equal
// currents close into a triangle. Unequal ones leave a gap, and the arrow
// that closes it is the current in the shared neutral. Every number drawn
// here comes from the trace (the phase amps and neutralAmps) or from the
// scenario (the breaker rating); nothing is computed that the engine did
// not already report. The diagram stays dark, like the rack elevation.

const SIZE = 120;
const CX = 60;
const CY = 58;
const RING = 42; // px radius of the outer ring: the breaker rating
const DOT_BELOW_A = 0.5; // under this the neutral is drawn as a dot
const MONO = "ui-monospace, monospace";

// Screen directions with up = 0° and clockwise positive: A at 0°, B at
// −120° (down and left), C at +120° (down and right).
const DIR: Record<Phase, [number, number]> = {
  A: [0, -1],
  B: [-Math.sqrt(3) / 2, 0.5],
  C: [Math.sqrt(3) / 2, 0.5],
};
const ORDER: Phase[] = ["A", "B", "C"];

function Arrow({
  x1, y1, x2, y2, color, width = 1.6,
}: {
  x1: number; y1: number; x2: number; y2: number; color: string; width?: number;
}) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 0.5) return null;
  const ux = dx / len;
  const uy = dy / len;
  const head = Math.min(5, len * 0.5);
  const bx = x2 - ux * head;
  const by = y2 - uy * head;
  const half = head * 0.45;
  return (
    <g>
      <line
        x1={x1} y1={y1} x2={bx} y2={by}
        stroke={color} strokeWidth={width} strokeLinecap="round"
      />
      <polygon
        points={`${x2},${y2} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`}
        fill={color}
      />
    </g>
  );
}

export function PhasorRose({
  amps,
  neutralAmps,
  tripped,
  breakerAmps,
}: {
  amps: Record<Phase, number>;
  neutralAmps: number;
  tripped: Set<Phase>;
  breakerAmps?: number;
}) {
  const titleId = useId();
  const largest = Math.max(amps.A, amps.B, amps.C);
  // One scale for every arrow. The ring is the breaker rating; an overloaded
  // phase shrinks the ring so its arrow still fits the drawing.
  const full = Math.max(breakerAmps ?? 0, largest, 1e-9);
  const px = RING / full;
  const ringR = breakerAmps ? breakerAmps * px : RING;

  // Tip-to-tail path from the centre.
  const points: [number, number][] = [[CX, CY]];
  for (const p of ORDER) {
    const [x, y] = points[points.length - 1];
    points.push([x + DIR[p][0] * amps[p] * px, y + DIR[p][1] * amps[p] * px]);
  }
  const [endX, endY] = points[3];

  // Where the same total would sit if it were shared equally.
  const mean = ((amps.A + amps.B + amps.C) / 3) * px;
  const b1: [number, number] = [CX, CY - mean];
  const b2: [number, number] = [b1[0] + DIR.B[0] * mean, b1[1] + DIR.B[1] * mean];

  const isDot = neutralAmps < DOT_BELOW_A;
  const label = isDot ? "N ≈ 0" : `N ${neutralAmps.toFixed(1)} A`;
  const list = `${amps.A.toFixed(1)}, ${amps.B.toFixed(1)} and ${amps.C.toFixed(1)} A`;
  const title =
    largest <= 0
      ? "Neutral current 0.0 A: no phase carries current."
      : `Neutral current ${neutralAmps.toFixed(1)} A: phases ${list} ${
          isDot ? "nearly cancel" : "do not cancel"
        }.`;

  return (
    <svg
      className="phasor-rose"
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      width={SIZE}
      height={SIZE}
      role="img"
      aria-labelledby={titleId}
    >
      <title id={titleId}>{title}</title>
      <rect x={0} y={0} width={SIZE} height={SIZE} rx={4} fill="#0d1420" stroke="#1f2935" />
      <circle cx={CX} cy={CY} r={ringR} fill="none" stroke="#2a3644" strokeWidth={1} />
      {breakerAmps ? (
        <text x={SIZE - 4} y={11} fontSize={8} textAnchor="end" fill="#9fb0c3" fontFamily={MONO}>
          ring {breakerAmps} A
        </text>
      ) : null}
      {mean > 0.5 && (
        <polygon
          className="phasor-balanced"
          points={`${CX},${CY} ${b1[0]},${b1[1]} ${b2[0]},${b2[1]}`}
          fill="none" stroke="#5d6f83" strokeWidth={0.8} strokeDasharray="2 2"
        />
      )}
      {ORDER.map((p, i) => {
        const [x1, y1] = points[i];
        const [x2, y2] = points[i + 1];
        if (tripped.has(p)) {
          // A tripped phase carries nothing: a grey stub that goes nowhere.
          return (
            <line
              key={p} className="phasor-tripped"
              x1={x1} y1={y1} x2={x1 + DIR[p][0] * 4} y2={y1 + DIR[p][1] * 4}
              stroke="#7d8896" strokeWidth={3}
            />
          );
        }
        return <Arrow key={p} x1={x1} y1={y1} x2={x2} y2={y2} color={PHASE_COLOR[p]} />;
      })}
      {isDot ? (
        <circle className="phasor-neutral" cx={CX} cy={CY} r={2.5} fill="var(--alarm)" />
      ) : (
        <g className="phasor-neutral">
          <Arrow x1={endX} y1={endY} x2={CX} y2={CY} color="var(--alarm)" width={2} />
        </g>
      )}
      <text
        className="phasor-label"
        x={CX} y={SIZE - 5} fontSize={10} textAnchor="middle"
        fill="#d7dee8" fontFamily={MONO}
      >
        {label}
      </text>
    </svg>
  );
}
