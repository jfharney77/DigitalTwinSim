import { kindStyles } from "@twinsim/twin-ui";
import type { PairState, TokenSegments } from "../types";
import { memoryParts } from "../turnStrip";

// DCI-266: each powered unit's memory to scale, with the reserve hatched. On
// the refusal the model is drawn under the one unit it does not fit in.
const W = 640;
const X0 = 10;
const ROW = 50;
const BAR_H = 24;
const KIND = kindStyles(["memory"] as const).memory;
const INK = "var(--dell-text, #222)";
const MUTED = "var(--dell-muted, #555)";

export function MemoryBars({ state, turns }: { state: PairState; turns: TokenSegments }) {
  const unitGb = turns.unitMemoryGb;
  const usable = unitGb - turns.reserveGbPerUnit;
  const asked = state.requestedModelGb;
  const scale = (W - 2 * X0) / Math.max(unitGb, turns.pair.modelGb);
  const units = [state.weightsFirstGb, state.weightsSecondGb]
    .slice(0, state.unitsPowered)
    .map((gb) => memoryParts(gb, unitGb, turns.reserveGbPerUnit));
  const labels = units.map(
    (u, i) =>
      `Unit ${i + 1}: ${u.weights > 0 ? `${u.weights} GB of weights` : "no weights"}, ${u.free} GB free, ${u.reserve} GB reserved`,
  );
  const refusal = `${asked} GB asked for, ${asked - usable} GB over the ${usable} GB one unit can give`;
  const limit = X0 + usable * scale;
  const ry = units.length * ROW + 20;
  return (
    <figure className="memory-bars">
      <svg
        viewBox={`0 0 ${W} ${(units.length + (state.loadRefused ? 1 : 0)) * ROW}`}
        role="img"
        aria-label={[...labels, ...(state.loadRefused ? [refusal] : [])].join(". ")}
      >
        <defs>
          <pattern id="gb10-reserve" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="5" stroke={MUTED} strokeWidth="1.6" />
          </pattern>
        </defs>
        {units.map((u, i) => {
          const y = i * ROW + 20;
          return (
            <g key={i}>
              <text x={X0} y={y - 6} fontSize="12" fill={INK}>{labels[i]}</text>
              <rect x={X0} y={y} width={u.weights * scale} height={BAR_H} fill={KIND.stroke} />
              <rect x={limit} y={y} width={u.reserve * scale} height={BAR_H} fill="url(#gb10-reserve)" />
              <rect x={X0} y={y} width={unitGb * scale} height={BAR_H} fill="none" stroke={KIND.stroke} />
            </g>
          );
        })}
        {state.loadRefused && (
          <g>
            <text x={X0} y={ry - 6} fontSize="12" fill={INK}>{refusal}</text>
            <rect x={X0} y={ry} width={usable * scale} height={BAR_H} fill={KIND.fill} stroke={KIND.stroke} />
            <rect
              x={limit}
              y={ry}
              width={(asked - usable) * scale}
              height={BAR_H}
              fill="none"
              stroke="var(--dell-text, #222)"
              strokeDasharray="4 3"
            />
          </g>
        )}
      </svg>
      <figcaption className="mini">
        Hatched: {turns.reserveGbPerUnit} GB per unit kept for the system and the context cache, the
        twin&rsquo;s estimate.
      </figcaption>
    </figure>
  );
}
