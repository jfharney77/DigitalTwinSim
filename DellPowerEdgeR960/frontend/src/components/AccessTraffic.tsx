import { GAUGE_MAX, flipShare, gauge, onlineSockets } from "../accessGlyphs";
import type { Arithmetic, PlacementState } from "../types";
import { LOCAL, REMOTE } from "./TrafficOverlay";

// Under the map, while queries run (DCI-216): one gauge per socket with both
// ceilings marked, and the remote share against the point where they meet.
// Drawn from the step's fields and the served arithmetic.

const X0 = 14;
const AXIS = 62; // 0 to GAUGE_MAX
const OFF = X0 + AXIS + 5; // where an off-scale tick's arrow sits
const ROW = 5;
const TOP = 9;

export function AccessTraffic({
  state,
  arithmetic,
}: {
  state: PlacementState;
  arithmetic: Arithmetic;
}) {
  const online = onlineSockets(state.activeRegions);
  const g = gauge(
    state.bandwidthPerSocketGbs,
    arithmetic.peakGbsPerSocket,
    state.linkCeilingGbs,
    state.bandwidthLimiter,
  );
  const flip = flipShare(
    arithmetic.peakGbsPerSocket,
    arithmetic.linkCapacityGbs,
    state.socketsOnline,
  );
  const remote = state.remotePer10k / 10000;
  const x = (at: number) => X0 + at * AXIS;
  const linkX = g.linkTick.offScale ? OFF : x(g.linkTick.at);
  const shareY = TOP + arithmetic.sockets * ROW + 9;
  const num = (v: number) => v.toLocaleString("en-US");
  const binds = g.ringed === "links" ? "links bind" : "channels bind";
  const summary =
    `Each online socket moves ${state.bandwidthPerSocketGbs} GB/s: ${binds}. ` +
    `Channel bus ${arithmetic.peakGbsPerSocket} GB/s, link ceiling ${num(state.linkCeilingGbs)} GB/s.`;
  return (
    <svg
      className="access-traffic"
      viewBox={`0 0 100 ${shareY + 9}`}
      role="img"
      aria-label={summary}
    >
      <rect x={0.3} y={0.3} width={99.4} height={shareY + 8.4} rx={1.5} fill="#0d1420" stroke="#1f2935" strokeWidth={0.4} />
      <g fontSize={1.9} fill="#c8d3e3">
        <text x={2} y={3.4}>Traffic per socket, 0 to {GAUGE_MAX} GB/s: {binds}</text>
        <text x={x(g.channelTick.at)} y={7.4} textAnchor="middle">
          channels {num(g.channelTick.gbs)}
        </text>
        <text
          x={g.linkTick.offScale ? 98 : linkX}
          y={g.linkTick.offScale ? 3.4 : 7.4}
          textAnchor={g.linkTick.offScale ? "end" : "middle"}
          fill={REMOTE}
        >
          links {num(g.linkTick.gbs)}, illustrative{g.linkTick.offScale ? " (off scale) →" : ""}
        </text>
      </g>
      {Array.from({ length: arithmetic.sockets }, (_, i) => {
        const socket = i + 1;
        const y = TOP + i * ROW;
        const up = online.includes(socket);
        const ringX = g.ringed === "links" ? linkX : x(g.channelTick.at);
        return (
          <g key={socket} fontSize={1.9}>
            <text x={2} y={y + 2.4} fill="#c8d3e3">socket {socket}</text>
            <rect x={X0} y={y} width={AXIS} height={3} fill="#1c2739" />
            {up && <rect x={X0} y={y} width={g.bar * AXIS} height={3} fill={LOCAL} fillOpacity={0.75} />}
            {up ? (
              <>
                <line x1={x(g.channelTick.at)} x2={x(g.channelTick.at)} y1={y - 0.6} y2={y + 3.6} stroke="#c8d3e3" strokeWidth={0.45} />
                {g.linkTick.offScale ? (
                  <path d={`M ${OFF - 3} ${y + 1.5} h 3 m -1.2 -1 l 1.2 1 l -1.2 1`} fill="none" stroke={REMOTE} strokeWidth={0.45} />
                ) : (
                  <line x1={linkX} x2={linkX} y1={y - 0.6} y2={y + 3.6} stroke={REMOTE} strokeWidth={0.6} />
                )}
                <circle cx={ringX} cy={y + 1.5} r={2.2} fill="none" stroke="#ffffff" strokeWidth={0.4} />
                <text x={98} y={y + 2.4} textAnchor="end" fill="#c8d3e3">
                  {state.bandwidthPerSocketGbs} GB/s
                </text>
              </>
            ) : (
              <text x={98} y={y + 2.4} textAnchor="end" fill="#c8d3e3">offline</text>
            )}
          </g>
        );
      })}
      <g fontSize={1.9} fill="#c8d3e3">
        <text x={2} y={shareY + 1.8}>remote</text>
        <rect x={X0} y={shareY} width={AXIS} height={2.4} fill="#1c2739" />
        <rect x={X0} y={shareY} width={remote * AXIS} height={2.4} fill={REMOTE} fillOpacity={0.75} />
        <line x1={x(flip)} x2={x(flip)} y1={shareY - 1.2} y2={shareY + 3.6} stroke="#ffffff" strokeWidth={0.45} />
        <text x={x(flip)} y={shareY - 2} textAnchor="middle">
          flip at {Math.round(flip * 1000) / 10}%
        </text>
        <text x={98} y={shareY + 1.8} textAnchor="end">{Math.round(remote * 1000) / 10}% now</text>
        <text x={X0} y={shareY + 6.2}>channels bind</text>
        <text x={X0 + AXIS} y={shareY + 6.2} textAnchor="end">links bind</text>
      </g>
    </svg>
  );
}
