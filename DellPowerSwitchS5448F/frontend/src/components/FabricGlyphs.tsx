import type { ReactNode } from "react";
import type { Arithmetic, FabricAnatomy, FabricRegion, FabricState } from "../types";
import {
  LEAF_A,
  LEAF_B,
  bondsPerDrawn,
  capacityBar,
  linkMarks,
  memberPips,
  restoreClock,
  versionBadges,
} from "../fabricGlyphs";
import type { Pip } from "../fabricGlyphs";

// The upgrade drawn over the map: member pips on each bond, the delay-restore
// ring, a version badge per leaf and the pair's server-facing capacity. The
// numbers come from ../fabricGlyphs; this only places them. The ring steps
// with the cursor, with no tween.

const FILLED = "#6ab585"; // the forwarding cable's green
const HOLLOW = "#8494aa";
const TEXT = "#c3d0e0";
const PLATE = "#0d1420";
const FAILED = "#e06c6c";
const RING = 2.4; // delay-restore ring radius, map units

export function FabricGlyphs({
  anatomy,
  margin,
  regionLook,
  trace,
  cursor,
  arithmetic,
}: {
  anatomy: FabricAnatomy;
  margin: number;
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  trace: FabricState[];
  cursor: number;
  arithmetic: Arithmetic;
}) {
  const state = trace[cursor];
  if (!state) return null;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const bonds = anatomy.regions.filter((r) => r.kind === "bond");
  const x = (r: FabricRegion) => r.x + margin;
  const y = (r: FabricRegion) => r.y + margin;

  // A glyph moves and fades with the region it sits on (the tour's layer peel).
  const on = (id: string, key: string, children: ReactNode) => {
    const look = regionLook?.(id);
    return (
      <g
        key={key}
        style={
          look
            ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
            : undefined
        }
      >
        {children}
      </g>
    );
  };

  const pips = memberPips(state);
  const pip = (cx: number, cy: number, value: Pip, leaf: string) => (
    <circle
      className="bond-pip"
      data-leaf={leaf}
      data-on={value}
      cx={cx}
      cy={cy}
      r={0.8}
      fill={value === "on" ? FILLED : "none"}
      stroke={value === "on" ? FILLED : HOLLOW}
      strokeWidth={0.3}
    />
  );

  const clock = restoreClock(trace, cursor, arithmetic.delayRestoreSeconds);
  const badges = versionBadges(trace, cursor);
  const bar = capacityBar(state, arithmetic);
  const logical = byId.get("logical-switch");
  const interconnect = byId.get("vlti");
  const last = bonds[bonds.length - 1];
  const circumference = 2 * Math.PI * RING;
  const marks = linkMarks(state);
  const heartbeat = byId.get("heartbeat");

  // A failed link: the block outlined and struck through, with "down" below.
  const failed = (r: FabricRegion) =>
    on(
      r.id,
      `down-${r.id}`,
      <g className="link-down" data-link={r.id}>
        <rect x={x(r)} y={y(r)} width={r.w} height={r.h} rx={0.8} fill="none" stroke={FAILED} strokeWidth={0.5} strokeDasharray="1.2 0.8" />
        <line x1={x(r)} y1={y(r) + r.h} x2={x(r) + r.w} y2={y(r)} stroke={FAILED} strokeWidth={0.4} />
        <rect x={x(r) + r.w / 2 - 3} y={y(r) + r.h + 0.3} width={6} height={2.4} rx={0.4} fill={PLATE} />
        <text x={x(r) + r.w / 2} y={y(r) + r.h + 2.1} textAnchor="middle" fill={FAILED} fontSize={1.7}>
          down
        </text>
      </g>,
    );

  const leafTag = (id: string, className: string, text: string) => {
    const leaf = byId.get(id);
    if (!leaf) return null;
    return on(
      id,
      `${className}-${id}`,
      <g className={className} data-leaf={id}>
        <rect x={x(leaf) + 2} y={y(leaf) + 8} width={17} height={3.2} rx={0.6} fill={PLATE} stroke={FAILED} strokeWidth={0.25} />
        <text x={x(leaf) + 10.5} y={y(leaf) + 10.3} textAnchor="middle" fill={TEXT} fontSize={1.7}>
          {text}
        </text>
      </g>,
    );
  };

  return (
    <g className="upgrade-glyphs" pointerEvents="none">
      {marks.vltiDown && interconnect && failed(interconnect)}
      {marks.heartbeatDown && heartbeat && failed(heartbeat)}
      {!clock && marks.shut.map((id) => leafTag(id, "ports-shut", "server ports shut"))}
      {marks.dualPrimary.map((id) => leafTag(id, "claims-primary", "acting primary"))}

      {bonds.map((b) =>
        on(
          b.id,
          b.id,
          <>
            {pip(x(b) + 2, y(b) + b.h / 2, pips.leafA, LEAF_A)}
            {pip(x(b) + b.w - 2, y(b) + b.h / 2, pips.leafB, LEAF_B)}
          </>,
        ),
      )}

      {last &&
        on(
          last.id,
          "per-bond",
          <g fill={TEXT} fontSize={1.8}>
            <text x={x(last) + last.w + 0.8} y={y(last) + 2.2}>
              × {bondsPerDrawn(arithmetic.servers, bonds.length)}
            </text>
            <text x={x(last) + last.w + 0.8} y={y(last) + 4.4}>
              each
            </text>
          </g>,
        )}

      {[LEAF_A, LEAF_B].map((id) => {
        const leaf = byId.get(id);
        if (!leaf || !badges[id]) return null;
        const bx = x(leaf) + leaf.w - 5.6;
        const by = y(leaf) + leaf.h - 4;
        return on(
          id,
          `badge-${id}`,
          <g className="version-badge" data-leaf={id}>
            <rect x={bx} y={by} width={4.4} height={2.8} rx={0.6} fill={PLATE} stroke={HOLLOW} strokeWidth={0.2} />
            <text x={bx + 2.2} y={by + 2} textAnchor="middle" fill={TEXT} fontSize={1.7}>
              {badges[id]}
            </text>
          </g>,
        );
      })}

      {clock &&
        byId.has(clock.leaf) &&
        (() => {
          const leaf = byId.get(clock.leaf)!;
          const cx = x(leaf) + 5;
          const cy = y(leaf) + 9.6;
          return on(
            clock.leaf,
            "clock",
            <g className="restore-clock">
              <circle cx={cx} cy={cy} r={RING} fill={PLATE} stroke="#2b3950" strokeWidth={0.8} />
              <circle
                cx={cx}
                cy={cy}
                r={RING}
                fill="none"
                stroke="var(--accent)"
                strokeWidth={0.8}
                strokeDasharray={`${clock.fraction * circumference} ${circumference}`}
                transform={`rotate(-90 ${cx} ${cy})`}
              />
              <rect x={cx + 3.4} y={cy - 2.5} width={14} height={5} rx={0.6} fill={PLATE} />
              <g fill={TEXT} fontSize={1.7}>
                <text x={cx + 4.2} y={cy - 0.4}>
                  ports held,
                </text>
                <text x={cx + 4.2} y={cy + 1.8}>
                  {clock.secondsLeft} s left
                </text>
              </g>
            </g>,
          );
        })()}

      {interconnect &&
        state.versionsInDomain === 2 &&
        on(
          interconnect.id,
          "versions",
          <g className="versions-tag">
            <rect
              x={x(interconnect) + interconnect.w / 2 - 5.5}
              y={y(interconnect) - 3.2}
              width={11}
              height={2.6}
              rx={0.6}
              fill={PLATE}
              stroke={HOLLOW}
              strokeWidth={0.2}
            />
            <text
              x={x(interconnect) + interconnect.w / 2}
              y={y(interconnect) - 1.3}
              textAnchor="middle"
              fill={TEXT}
              fontSize={1.7}
            >
              {state.versionsInDomain} versions
            </text>
          </g>,
        )}

      {logical &&
        on(
          logical.id,
          "capacity",
          <g className="capacity-bar">
            <rect x={x(logical)} y={y(logical) + logical.h + 0.4} width={logical.w} height={0.8} fill="#2b3950" />
            <rect
              className="capacity-fill"
              x={x(logical)}
              y={y(logical) + logical.h + 0.4}
              width={logical.w * bar.fraction}
              height={0.8}
              fill={FILLED}
            />
            <rect x={x(logical) + logical.w / 2 - 15} y={y(logical) + logical.h + 1.3} width={30} height={2} rx={0.4} fill={PLATE} />
            <text
              x={x(logical) + logical.w / 2}
              y={y(logical) + logical.h + 2.8}
              textAnchor="middle"
              fill={TEXT}
              fontSize={1.5}
            >
              {bar.label}
            </text>
          </g>,
        )}
    </g>
  );
}
