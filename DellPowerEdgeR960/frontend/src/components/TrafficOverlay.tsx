import { kindStyles } from "@twinsim/twin-ui";
import type { PairLink, ringArcs } from "../accessGlyphs";
import type { NodeRegion } from "../types";

// Where the accesses go, drawn over the floorplan in the anatomy's own units:
// a local/remote ring on each processor and the six socket-pair links, routed
// through the corridor between the two processor boards. Which socket each
// real link reaches is not published, so these six are the model's, not a
// wiring diagram. Nothing moves, so reduced motion needs no special case.

const STYLE = kindStyles(["memory", "interconnect", "cpu"] as const);
export const LOCAL = STYLE.memory.text;
export const REMOTE = STYLE.interconnect.text;

// The routes, between processor edges, for the pair "a-b". Sockets 3 and 4 are
// the upper board, 1 and 2 the lower.
const ROUTES: Record<string, [number, number][]> = {
  "1-3": [[29.5, 38], [29.5, 26]],
  "2-4": [[64.5, 38], [64.5, 26]],
  "3-4": [[31.5, 26], [31.5, 27.6], [62.5, 27.6], [62.5, 26]],
  "1-2": [[31.5, 38], [31.5, 36.4], [62.5, 36.4], [62.5, 38]],
  "2-3": [[33.5, 26], [33.5, 29.2], [60.5, 34.8], [60.5, 38]],
  "1-4": [[33.5, 38], [33.5, 34.8], [60.5, 29.2], [60.5, 26]],
};
const WIDTH = 1.1; // a full link

export function TrafficOverlay({
  regions,
  margin,
  ring,
  online,
  links,
}: {
  regions: NodeRegion[];
  margin: number;
  ring: ReturnType<typeof ringArcs>;
  online: number[];
  links: PairLink[];
}) {
  const cpus = regions.filter((r) => r.kind === "cpu");
  const live = links.find((l) => !l.dark);
  const percent = live ? Math.round(live.fill * 1000) / 10 : 0;
  const R = 2.6;
  const C = 2 * Math.PI * R;
  return (
    <g className="traffic" pointerEvents="none" aria-hidden="true">
      <g transform={`translate(${margin} ${margin})`} fill="none">
        {links.map((l) => {
          const points = ROUTES[`${l.a}-${l.b}`].map((p) => p.join(",")).join(" ");
          return (
            <g key={`${l.a}-${l.b}`} data-link={`${l.a}-${l.b}`} data-dark={l.dark}>
              <polyline
                points={points}
                stroke="#3a4a6b"
                strokeWidth={l.dark ? 0.3 : WIDTH}
                strokeDasharray={l.dark ? "0.8 0.8" : undefined}
              />
              {!l.dark && <polyline points={points} stroke={REMOTE} strokeWidth={WIDTH * l.fill} />}
            </g>
          );
        })}
      </g>
      {/* Readouts in the free corridor on both sides of the links. */}
      <g fontSize={1.45} textAnchor="middle" fill="#c8d3e3">
        <text x={margin + 22.5} y={margin + 29.6}>links {percent}% full</text>
        <text x={margin + 22.5} y={margin + 31.8}>of 40 GB/s</text>
        <text x={margin + 22.5} y={margin + 34}>(illustrative)</text>
        <text x={margin + 72} y={margin + 30.7}>topology</text>
        <text x={margin + 72} y={margin + 32.9}>to confirm</text>
      </g>
      {cpus.map((r) => {
        const cx = margin + r.x + r.w / 2;
        const top = margin + r.y;
        const cy = top + 8;
        const up = online.includes(r.socket);
        return (
          <g key={r.id} data-ring={r.socket} textAnchor="middle">
            <text x={cx} y={top + 2.6} fontSize={1.7} fill={STYLE.cpu.text}>
              CPU {r.socket}
            </text>
            {up ? (
              <>
                <circle cx={cx} cy={cy} r={R} fill="none" stroke={REMOTE} strokeWidth={1.3} />
                <circle
                  cx={cx}
                  cy={cy}
                  r={R}
                  fill="none"
                  stroke={LOCAL}
                  strokeWidth={1.3}
                  strokeDasharray={`${C * ring.local} ${C}`}
                  transform={`rotate(-90 ${cx} ${cy})`}
                />
                {/* A backing, so the two colours read on a lit processor too. */}
                <rect x={cx - r.w / 2 + 0.6} y={cy + 4.4} width={r.w - 1.2} height={8.6} rx={0.6} fill="#0d1420" />
                <g fontSize={1.45}>
                  <text x={cx} y={cy + 6.2} fill={LOCAL}>{ring.localPercent}%</text>
                  <text x={cx} y={cy + 8} fill={LOCAL}>local</text>
                  <text x={cx} y={cy + 10.3} fill={REMOTE}>{ring.remotePercent}%</text>
                  <text x={cx} y={cy + 12.1} fill={REMOTE}>remote</text>
                </g>
              </>
            ) : (
              <text x={cx} y={cy} fontSize={1.6} fill="#c8d3e3">offline</text>
            )}
          </g>
        );
      })}
    </g>
  );
}
