import type { SocketBar } from "../capBars";
import type { NodeRegion } from "../types";
import { LOCAL, REMOTE } from "./TrafficOverlay";

// The power cap on the floorplan (DCI-253): on each processor two bars, its
// clock as a share of full clock and its watts as a share of a full socket's.
// Every figure is the twin's estimate, read from the served row. Nothing
// moves, so reduced motion needs no special case.

const BAR_W = 2.1;
const BAR_TOP = 5.2;
const BAR_H = 10.5;

export function CapOverlay({
  regions,
  margin,
  bars,
}: {
  regions: NodeRegion[];
  margin: number;
  bars: SocketBar[];
}) {
  const cpus = regions.filter((r) => r.kind === "cpu");
  return (
    <g className="cap-overlay" pointerEvents="none" aria-hidden="true">
      <g transform={`translate(${margin} ${margin})`}>
        {cpus.map((r) => {
          const b = bars.find((x) => x.socket === r.socket);
          if (!b) return null;
          const cx = r.x + r.w / 2;
          const x1 = cx - BAR_W - 0.35;
          const x2 = cx + 0.35;
          const y0 = r.y + BAR_TOP;
          return (
            <g key={r.id} data-socket={r.socket} fontSize={1.45} textAnchor="middle" fill="#c8d3e3">
              <text x={cx} y={r.y + 2.3} fontSize={1.6}>
                CPU {r.socket}
              </text>
              <text x={cx} y={r.y + 4.2}>
                {b.hot ? "load ×2" : b.atFloor ? "at floor" : ""}
              </text>
              <rect x={x1} y={y0} width={BAR_W} height={BAR_H} fill="#1c2739" />
              <rect x={x2} y={y0} width={BAR_W} height={BAR_H} fill="#1c2739" />
              <rect
                x={x1}
                y={y0 + BAR_H * (1 - b.clock)}
                width={BAR_W}
                height={BAR_H * b.clock}
                fill={LOCAL}
                fillOpacity={0.8}
              />
              <rect
                x={x2}
                y={y0 + BAR_H * (1 - b.watts)}
                width={BAR_W}
                height={BAR_H * b.watts}
                fill={REMOTE}
                fillOpacity={0.8}
              />
              <text x={cx} y={y0 + BAR_H + 2}>
                {b.clockLabel}
              </text>
              <text x={cx} y={y0 + BAR_H + 3.9}>
                {b.wattsLabel}
              </text>
              {b.pacing && (
                <rect
                  x={r.x + 0.4}
                  y={r.y + 0.4}
                  width={r.w - 0.8}
                  height={r.h - 0.8}
                  rx={0.6}
                  fill="none"
                  stroke="#ffffff"
                  strokeWidth={0.3}
                />
              )}
            </g>
          );
        })}
      </g>
    </g>
  );
}
