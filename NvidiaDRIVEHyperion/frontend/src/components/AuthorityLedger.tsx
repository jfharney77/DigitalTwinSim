import {
  COMPACT_CHAPTERS,
  chapters,
  formatMs,
  holdAt,
  holdStrip,
  shadowBar,
} from "../authorityGlyphs";
import type { Holder } from "../authorityGlyphs";
import type { DriveState } from "../types";

// The authority ledger drawn on the map: a ribbon of who held the wheel, one
// chapter per step; the command hold as road beside a car; and the standby's
// unused compute along lane B. Numbers come from ../authorityGlyphs.

/** Height the map's view box gains to hold the band, in map units. */
export const BAND = 19;

const FILL: Record<Holder, { fill: string; stroke: string; name: string }> = {
  a: { fill: "#1f3a5c", stroke: "#6aa5e0", name: "A" },
  held: { fill: "url(#held-hatch)", stroke: "#6aa5e0", name: "held" },
  b: { fill: "#1f4a36", stroke: "#6ab585", name: "B" },
  nobody: { fill: "#2a313d", stroke: "#6b7688", name: "nobody" },
  vehicle: { fill: "#4a3a1c", stroke: "#d0a45a", name: "vehicle" },
};

const TEXT = "#dbe5f2";
const MUTED = "#a3b1c6";
const PLATE = "#0d1420";
const METRE = 1.8; // map units per metre on the hold strip

export function AuthorityLedger({
  trace,
  cursor,
  compact,
  width,
  top,
  laneB,
}: {
  trace: DriveState[];
  cursor: number;
  compact: boolean;
  width: number; // the view box's width
  top: number; // the band's top edge
  laneB?: { x: number; y: number; w: number };
}) {
  const all = chapters(trace, trace.length - 1);
  const shown = chapters(trace, cursor);
  const first = compact ? Math.max(0, shown.length - COMPACT_CHAPTERS) : 0;
  const slots = compact ? Math.min(COMPACT_CHAPTERS, all.length) : all.length;
  const left = 2.5 + (first > 0 ? 4 : 0);
  const slot = (width - 2.5 - left) / slots;
  const ribbonY = top + 10.5;

  const heldAt = shown.findIndex((c) => c.holder === "held");
  const hold = holdAt(trace, cursor);
  const shadow = shadowBar(trace, cursor);

  let strip = null;
  if (hold && heldAt >= first) {
    const { metres, carMetres } = holdStrip(hold.speedKph, hold.holdMs);
    const stripW = 36;
    const over = left + (heldAt - first + 0.5) * slot;
    const x = Math.max(2.5, Math.min(width - 2.5 - stripW, over - stripW / 2));
    const carX = x + 2;
    const carW = carMetres * METRE;
    const gapX = carX + carW;
    const gapW = metres * METRE;
    const road = top + 6.6;
    strip = (
      <g className="hold-strip">
        <rect x={x} y={top + 0.4} width={stripW} height={9.2} rx={0.8} fill="#111a28" stroke="#243246" strokeWidth={0.2} />
        <line x1={x + 1} y1={road} x2={x + stripW - 1} y2={road} stroke="#6b7688" strokeWidth={0.3} />
        {/* The car, seen from the side, at the front edge of the hold. */}
        <path
          d={`M ${carX} ${road - 0.5} v -1.3 h ${carW * 0.2} l ${carW * 0.15} -1.1 h ${carW * 0.35} l ${carW * 0.15} 1.1 h ${carW * 0.15} v 1.3 z`}
          fill="#2a313d"
          stroke={MUTED}
          strokeWidth={0.2}
        />
        <circle cx={carX + carW * 0.22} cy={road - 0.55} r={0.5} fill={PLATE} stroke={MUTED} strokeWidth={0.2} />
        <circle cx={carX + carW * 0.78} cy={road - 0.55} r={0.5} fill={PLATE} stroke={MUTED} strokeWidth={0.2} />
        <path
          className="hold-bracket"
          d={`M ${gapX} ${road - 2.1} v -0.9 h ${gapW} v 0.9`}
          fill="none"
          stroke="var(--accent)"
          strokeWidth={0.35}
        />
        <g fill={TEXT} fontSize={1.6}>
          <text x={x + 1.4} y={top + 2.4}>
            {metres.toFixed(1)} m of road in {formatMs(hold.holdMs)}
          </text>
          <text x={x + 1.4} y={top + 8.8} fill={MUTED} fontSize={1.4}>
            {hold.stopMetres > 0
              ? `then the vehicle's brake stops in ${hold.stopMetres.toFixed(1)} m`
              : `illustrative car, ${carMetres} m long`}
          </text>
        </g>
      </g>
    );
  }

  return (
    <g className="authority-ledger" pointerEvents="none">
      <defs>
        <pattern id="held-hatch" width={1.4} height={1.4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width={1.4} height={1.4} fill="#1f3a5c" />
          <line x1={0} y1={0} x2={0} y2={1.4} stroke="#6aa5e0" strokeWidth={0.6} />
        </pattern>
      </defs>

      {laneB && shadow.ms > 0 && (
        <g className="shadow-track">
          <rect x={laneB.x} y={laneB.y - 0.55} width={laneB.w * shadow.fraction} height={0.5} fill="#8fa3bf" opacity={0.7} />
          <text
            x={laneB.x + laneB.w}
            y={laneB.y - 1.2}
            textAnchor="end"
            fontSize={1.4}
            fill={MUTED}
            stroke={PLATE}
            strokeWidth={0.5}
            paintOrder="stroke"
          >
            computed on B, not used: {shadow.ms.toLocaleString("en-US")} ms
          </text>
        </g>
      )}

      <rect x={0.5} y={top} width={width - 1} height={BAND - 0.5} rx={1.5} fill={PLATE} />
      {strip}

      {first > 0 && (
        <text x={2.5} y={ribbonY + 3.4} fill={MUTED} fontSize={2.2}>
          …
        </text>
      )}
      {Array.from({ length: slots }, (_, i) => {
        const chapter = shown[first + i];
        const x = left + i * slot;
        const look = chapter?.holder ? FILL[chapter.holder] : null;
        return (
          <g
            key={i}
            className={chapter ? "chapter" : "chapter-empty"}
            data-holder={chapter?.holder ?? undefined}
          >
            <rect
              x={x + 0.2}
              y={ribbonY}
              width={slot - 0.4}
              height={5.4}
              rx={0.5}
              fill={look ? look.fill : "none"}
              stroke={look ? look.stroke : "#2b3950"}
              strokeWidth={0.25}
            />
            {chapter && (
              <>
                {/* A plate keeps the words readable over the hatching. */}
                {chapter.holder === "held" && (
                  <rect x={x + slot / 2 - 3.6} y={ribbonY + 0.5} width={7.2} height={4.4} rx={0.4} fill={PLATE} />
                )}
                <g fill={TEXT} textAnchor="middle" fontSize={1.6}>
                  <text x={x + slot / 2} y={ribbonY + 2.3}>
                    {look ? look.name : "parked"}
                  </text>
                  <text x={x + slot / 2} y={ribbonY + 4.3}>
                    {chapter.label}
                  </text>
                </g>
              </>
            )}
          </g>
        );
      })}
      <text x={2.5} y={ribbonY + 7.8} fill={MUTED} fontSize={1.4}>
        Who held the wheel: one chapter per step, not to scale
      </text>
    </g>
  );
}
