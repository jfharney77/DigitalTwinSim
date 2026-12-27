import {
  TICK_H,
  TICK_W,
  driveLink,
  drivePips,
  mirrorPath,
  pairTicks,
  pipCount,
  seam,
  since,
  symmetricSteps,
  vaultArrows,
} from "../pairMarks";
import type { Point, Rect, Step } from "../pairMarks";

// The pair's four layers (DCI-384), drawn over the chassis map in the
// anatomy's own units. All geometry and every count comes from pairMarks.ts;
// nothing moves, so there is no reduced-motion variant to keep.

const HEAD = 0.9; // arrowhead length

function arrowHead([x, y]: Point, leftward: boolean): string {
  const back = leftward ? x + HEAD : x - HEAD;
  return `M${x} ${y}L${back} ${y - HEAD * 0.45}L${back} ${y + HEAD * 0.45}Z`;
}

export function PairOverlay({
  regions,
  trace,
  cursor,
}: {
  regions: readonly Rect[];
  trace: readonly Step[];
  cursor: number;
}) {
  const state = trace[cursor] ?? null;
  const line = seam(regions);
  const count = symmetricSteps(trace);
  const { ticks } = pairTicks(state?.activeRegions ?? [], regions);
  const arrows = vaultArrows(state, regions);
  const mirror = since(trace, cursor, "services") ? mirrorPath(regions) : null;
  const enclosure = regions.find((r) => r.kind === "storage");
  const pips = enclosure ? drivePips(enclosure, pipCount(enclosure.label)) : [];
  const drivesLit = since(trace, cursor, "drives");
  const link = driveLink(regions);
  return (
    <g data-symmetric={count.symmetric} data-powered={count.powered}>
      {line &&
        line.segments.map(([from, to]) => (
          <line key={from} className="pm-seam" x1={from} x2={to} y1={line.y} y2={line.y} />
        ))}
      {link && (
        <line
          className={drivesLit ? "pm-drive-link pm-lit" : "pm-drive-link"}
          x1={link.from[0]}
          y1={link.from[1]}
          x2={link.to[0]}
          y2={link.to[1]}
        />
      )}
      {pips.map((p, i) => (
        <rect
          key={i}
          className={drivesLit ? "pm-pip pm-lit" : "pm-pip"}
          x={p.x}
          y={p.y}
          width={p.w}
          height={p.h}
          rx={0.2}
        />
      ))}
      {mirror && (
        <g className="pm-mirror" data-via={mirror.via.join(" ")}>
          <polyline points={mirror.points.map((p) => p.join(",")).join(" ")} />
          {[mirror.points[0], mirror.points[mirror.points.length - 1]].map(([x, y]) => (
            <circle key={y} cx={x} cy={y} r={0.55} />
          ))}
        </g>
      )}
      {arrows.map((a) => (
        <g key={a.side} className={a.dashed ? "pm-vault-path pm-dashed" : "pm-vault-path"}>
          <line x1={a.from[0]} y1={a.from[1]} x2={a.to[0] + (a.to[0] < a.from[0] ? HEAD : -HEAD)} y2={a.to[1]} />
          <path d={arrowHead(a.to, a.to[0] < a.from[0])} />
        </g>
      ))}
      {ticks.map((t) => (
        <rect
          key={t.id}
          className={t.matched ? "pm-tick" : "pm-tick pm-tick-alone"}
          data-tick={t.id}
          x={t.x}
          y={t.y}
          width={TICK_W}
          height={TICK_H}
        />
      ))}
    </g>
  );
}

// Each layer named once, under the map. The counts are computed, and the
// wording about the vault and the mirror is the anatomy's own.
export function PairLegend({
  regions,
  trace,
}: {
  regions: readonly Rect[];
  trace: readonly Step[];
}) {
  const count = symmetricSteps(trace);
  const enclosure = regions.find((r) => r.kind === "storage");
  const drives = enclosure ? pipCount(enclosure.label) : 0;
  return (
    <ul className="pair-legend">
      <li>
        <svg viewBox="0 0 24 12" aria-hidden="true">
          <line className="pm-seam" x1={0} x2={24} y1={6} y2={6} />
          <rect className="pm-tick" x={9} y={0.5} width={5} height={3.6} />
          <rect className="pm-tick" x={9} y={7.9} width={5} height={3.6} />
        </svg>
        <span>
          The seam between Node A and Node B. A tick on each side marks a lit part, and a
          hollow orange tick is a part whose partner is dark. Both nodes are lit alike on{" "}
          <span className="pair-count">
            {count.symmetric} of {count.powered}
          </span>{" "}
          powered steps.
        </span>
      </li>
      <li>
        <svg viewBox="0 0 24 12" aria-hidden="true">
          <g className="pm-vault-path pm-dashed">
            <line x1={24} x2={7} y1={6} y2={6} />
            <path d="M1 6L7 3L7 9Z" />
          </g>
        </svg>
        <span>
          The vault path, on the vault step. On a power loss each cache is copied to its own
          node's vault flash. It is dashed because this was a clean return: the vault is
          checked and nothing is restored from it.
        </span>
      </li>
      <li>
        <svg viewBox="0 0 24 12" aria-hidden="true">
          <g className="pm-mirror">
            <polyline points="2,3 12,3 12,9 22,9" />
            <circle cx={2} cy={3} r={1.6} />
            <circle cx={22} cy={9} r={1.6} />
          </g>
        </svg>
        <span>
          Cache mirroring, from data services on. Every write is mirrored to the partner node
          over the fabric before the host is acknowledged.
        </span>
      </li>
      {drives > 0 && (
        <li>
          <svg viewBox="0 0 24 12" aria-hidden="true">
            <rect className="pm-pip pm-lit" x={2} y={2.5} width={8} height={7} rx={1} />
            <line className="pm-drive-link pm-lit" x1={10} x2={24} y1={6} y2={6} />
          </svg>
          <span>
            {drives} drives in this configuration, lit from discovery on. They join the fabric
            bus, not either node's board.
          </span>
        </li>
      )}
    </ul>
  );
}
