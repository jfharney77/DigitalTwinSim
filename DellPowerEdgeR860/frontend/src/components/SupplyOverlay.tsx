import { supplyBars } from "../feedBars";
import type { FeedState, NodeRegion } from "../types";

// What each supply gives at this step, drawn on its bay, and the voltage and
// amps on its feed. Nothing moves, so reduced motion needs no special case.

const BAR_TOP = 8.6;
const FULL = "#ff9a6b";

export function SupplyOverlay({
  regions,
  margin,
  state,
  look,
}: {
  regions: NodeRegion[];
  margin: number;
  state: FeedState;
  look?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const psus = regions.filter((r) => r.kind === "power");
  const feeds = regions.filter((r) => r.kind === "outlet");
  const bars = supplyBars(state, psus.length);
  const styleOf = (id: string) => {
    const l = look?.(id);
    return l ? { opacity: l.opacity, transform: `translate(${l.dx}px, ${l.dy}px)` } : undefined;
  };
  return (
    <g className="supply-overlay" pointerEvents="none" aria-hidden="true">
      <g transform={`translate(${margin} ${margin})`} fontSize={1.35} textAnchor="middle" fill="#dbe4f0">
        {psus.map((r, i) => {
          const b = bars[i];
          const cx = r.x + r.w / 2;
          const h = r.h - BAR_TOP - 1.2;
          return (
            <g key={r.id} style={styleOf(r.id)}>
              <text x={cx} y={r.y + 2.3}>PSU {b.supply}</text>
              {b.present ? (
                <>
                  <text x={cx} y={r.y + 4.6} fill={b.full ? FULL : undefined}>
                    {b.carried.toLocaleString("en-US")} W
                  </text>
                  <text x={cx} y={r.y + 6.6} fontSize={1.15}>
                    of {b.output.toLocaleString("en-US")}
                  </text>
                  <rect x={r.x + 1.2} y={r.y + BAR_TOP} width={r.w - 2.4} height={h} fill="#1c2739" />
                  <rect
                    x={r.x + 1.2}
                    y={r.y + BAR_TOP + h * (1 - b.fill)}
                    width={r.w - 2.4}
                    height={h * b.fill}
                    fill={b.full ? FULL : "#6fd3a0"}
                    fillOpacity={0.85}
                  />
                </>
              ) : (
                <>
                  <text x={cx} y={r.y + 4.6}>pulled</text>
                  <rect
                    x={r.x + 1.2}
                    y={r.y + BAR_TOP}
                    width={r.w - 2.4}
                    height={h}
                    fill="#0d1420"
                    stroke="#8494aa"
                    strokeWidth={0.2}
                    strokeDasharray="0.8 0.6"
                  />
                </>
              )}
            </g>
          );
        })}
        {feeds.map((r, i) => {
          const b = bars[i];
          const cx = r.x + r.w / 2;
          const mid = r.y + r.h / 2;
          return (
            <g key={r.id} style={styleOf(r.id)} fontSize={1.2}>
              <text x={cx} y={r.y + 2.3}>feed {i + 1}</text>
              <text x={cx} y={mid - 2}>{state.line === "high" ? "200 to" : "100 to"}</text>
              <text x={cx} y={mid - 0.2}>{state.line === "high" ? "240 V" : "120 V"}</text>
              {b?.present && state.wallAmpsPerFeed > 0 && (
                <>
                  <text x={cx} y={r.y + r.h - 3.4}>{state.wallAmpsPerFeed.toFixed(1)} A</text>
                  <text x={cx} y={r.y + r.h - 1.5} fontSize={1.05}>estimate</text>
                </>
              )}
              {!b?.present && <text x={cx} y={r.y + r.h - 3.4}>unused</text>}
            </g>
          );
        })}
      </g>
    </g>
  );
}
