import type { ClusterAnatomy, ClusterRegion, PoolHeal, PoolState, RegionKind } from "../types";
import { healGauge } from "../healGauge";
import {
  GHOST_ROOM,
  ghostFor,
  stripeCells,
  stripeName,
  stripeShape,
} from "../stripeGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so the
// layout is data (anatomy.py), not code. The `active` set lights regions up
// during playback.
//
// Three things are drawn from the trace and nothing else: a node the cluster
// has admitted but not pooled gets a dashed outline (`unprovisioned`), the
// policy move is drawn as arcs from the source pool's nodes to the target
// pool's (`move`), and the caption says how many pools sit under the one
// namespace.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "namespace", "pool", "node", "policy", "network", "client",
  "chassis", "bay", "cpu", "memory", "power", "nic",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ClusterView({
  anatomy,
  active,
  selected,
  unprovisioned,
  move,
  caption,
  onSelect,
  onHover,
  pools,
  phase,
  heal,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // Nodes in the cluster but in no pool, straight from the trace step.
  unprovisioned?: readonly string[];
  // The policy move in flight: node ids of the pool data leaves and of the
  // pool it lands on. Null when nothing is moving.
  move?: { from: readonly string[]; to: readonly string[] } | null;
  // The second caption line, built by the caller from the trace step.
  caption?: string;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step's node pools and phase. With them the map draws each
  // pool's stripe under its nodes, and the ghost node; without them (tour,
  // anatomy, use cases) it draws as before.
  pools?: readonly PoolState[];
  phase?: string;
  // The step's heal figures (/api/heal). With them the map draws a fill
  // gauge under each pool bar and a tick at the pool's heal line.
  heal?: readonly PoolHeal[];
  // Tour mode: a camera box in the anatomy's own coordinates, and a per-region
  // look (ghosting + peel offset). Without them the map draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: anatomy.height,
    tourCamera,
  });
  const camera = tourCamera ?? panZoom.camera;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ClusterRegion) => r.x + MARGIN;
  const ry = (r: ClusterRegion) => r.y + MARGIN;
  const mid = (r: ClusterRegion) => rx(r) + r.w / 2;
  // The full frame is W x (H + 6.5): the map, its outline margin, and two
  // caption lines below. A camera box's size scales into that frame (so
  // every zoom keeps the frame's aspect), but its centre is placed where the
  // map actually draws it (map coords + MARGIN), then the box is clamped to
  // the frame. Scaling the position too would drift the view by up to ~9
  // units toward the bottom of the map and frame the wrong regions. The
  // whole-map box still clamps to exactly the default viewBox (no jump on
  // the first tween).
  const FULL_H = H + 6.5;
  // Room on the right for the ghost node, held on every step so the map does
  // not change size when it appears.
  const frameW = W + (pools ? GHOST_ROOM : 0);
  const sx = W / anatomy.width;
  const sy = FULL_H / anatomy.height;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), Math.max(lo, hi));
  let viewBox = `0 0 ${frameW} ${FULL_H}`;
  if (camera) {
    const vw = Math.min(camera.w * sx, frameW);
    const vh = Math.min(camera.h * sy, FULL_H);
    const vx = clamp(camera.x + camera.w / 2 + MARGIN - vw / 2, 0, frameW - vw);
    const vy = clamp(camera.y + camera.h / 2 + MARGIN - vh / 2, 0, FULL_H - vh);
    viewBox = `${vx} ${vy} ${vw} ${vh}`;
  }

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const waiting = new Set(unprovisioned ?? []);
  const moveFrom = (move?.from ?? []).flatMap((id) => byId.get(id) ?? []);
  const moveTo = (move?.to ?? []).flatMap((id) => byId.get(id) ?? []);
  const namespaceActive = anatomy.regions.some(
    (r) => r.kind === "namespace" && (active?.has(r.id) ?? false),
  );

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} map`}
      onClick={() => onSelect?.(null)}
    >
      <defs>
        {/* Soft glow for the one shape that spans every node. */}
        <filter id="ns-glow" x="-20%" y="-60%" width="140%" height="220%">
          <feGaussianBlur stdDeviation="0.9" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <rect
        x={0.5}
        y={0.5}
        width={frameW - 1}
        height={H - 1}
        rx={1.5}
        fill="#0d1420"
        stroke="#1f2935"
        strokeWidth={0.6}
      />

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isNamespace = r.kind === "namespace";
        const isWaiting = waiting.has(r.id);
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? isNamespace
              ? "#5fc4d4"
              : "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
            style={
              look
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={isNamespace ? 1.4 : 0.8}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : isNamespace ? 0.4 : 0.25}
              strokeDasharray={isWaiting ? "0.9 0.7" : undefined}
              opacity={isNamespace ? 0.92 : 1}
              filter={isNamespace && isActive ? "url(#ns-glow)" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isSel || isActive ? (isNamespace ? "#8fe3f0" : "var(--accent)") : style.text}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={isSel || isActive ? (isNamespace ? "#8fe3f0" : "var(--accent)") : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* The policy move: from every node of the source pool to every node
          of the target pool, as arcs over the node row. */}
      {moveFrom.length > 0 && moveTo.length > 0 && (
        <g
          stroke="var(--accent)"
          strokeWidth={0.3}
          fill="none"
          opacity={0.7}
          pointerEvents="none"
        >
          {moveFrom.map((a) =>
            moveTo.map((b) => {
              const y = ry(a) + 1.2;
              const lift = Math.min(5, Math.abs(mid(b) - mid(a)) * 0.08);
              return (
                <path
                  key={`mv-${a.id}-${b.id}`}
                  d={`M ${mid(a)} ${y} Q ${(mid(a) + mid(b)) / 2} ${y - lift} ${mid(b)} ${y}`}
                />
              );
            }),
          )}
        </g>
      )}
      {/* One stripe per provisioned pool, two cells under each node. */}
      {pools && (
        <defs>
          <pattern id="f910-parity" width={0.9} height={0.9} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width={0.9} height={0.9} fill="#2a2110" />
            <rect width={0.4} height={0.9} fill="#f2c063" />
          </pattern>
        </defs>
      )}
      {pools?.map((p) => {
        const nodes = p.nodeIds.flatMap((id) => byId.get(id) ?? []);
        const cells = stripeCells(nodes, p);
        if (cells.length === 0) return null;
        return (
          <g
            key={`stripe-${p.id}`}
            className="pool-stripe"
            role="img"
            aria-label={stripeName(p)}
          >
            <title>{stripeName(p)}</title>
            {cells.map((c, i) => (
              <rect
                key={i}
                className={c.parity ? "stripe-cell parity" : "stripe-cell"}
                x={c.x + MARGIN}
                y={c.y + MARGIN}
                width={c.w}
                height={c.h}
                rx={0.2}
                fill={c.parity ? "url(#f910-parity)" : "#5fc4d4"}
                stroke={c.parity ? "#f2c063" : "#5fc4d4"}
                strokeWidth={0.18}
              />
            ))}
          </g>
        );
      })}
      {/* How full each pool is, and the heal line: the most it can hold and
          still re-protect after losing a node (the twin's estimate). */}
      {heal?.map((h) => {
        const bar = byId.get(h.poolId);
        const g = bar ? healGauge(bar, h) : null;
        if (!g) return null;
        return (
          <g
            key={`heal-${h.poolId}`}
            className={g.over ? "heal-gauge over" : "heal-gauge"}
            role="img"
            aria-label={g.name}
          >
            <title>{g.name}</title>
            <rect
              x={g.track.x + MARGIN}
              y={g.track.y + MARGIN}
              width={g.track.w}
              height={g.track.h}
              rx={0.2}
              fill="#16202e"
              stroke="#8496ad"
              strokeWidth={0.12}
            />
            <rect
              className="heal-fill"
              x={g.fill.x + MARGIN}
              y={g.fill.y + MARGIN}
              width={g.fill.w}
              height={g.fill.h}
              rx={0.2}
              fill={g.over ? "#f2c063" : "#5fc4d4"}
            />
            <rect
              className="heal-tick"
              x={g.tickX + MARGIN - 0.15}
              y={g.tickY1 + MARGIN}
              width={0.3}
              height={g.tickY2 - g.tickY1}
              fill="#e8eef7"
            />
          </g>
        );
      })}
      {pools?.map((p) => {
        const poolRegion = byId.get(p.id);
        if (!poolRegion || p.stripeDataUnits === 0) return null;
        return (
          <text
            key={`shape-${p.id}`}
            x={rx(poolRegion) + poolRegion.w - 1}
            y={ry(poolRegion) + poolRegion.h / 2 + 0.6}
            textAnchor="end"
            fill="#e8eef7"
            fontSize={1.7}
            pointerEvents="none"
            aria-hidden="true"
          >
            {stripeShape(p)}
          </text>
        );
      })}
      {pools && (() => {
        const ghost = ghostFor(pools, phase ?? "", byId);
        if (!ghost) return null;
        const cx = ghost.x + MARGIN + ghost.w / 2;
        const cy = ghost.y + MARGIN + ghost.h / 2;
        return (
          <g className="ghost-node" role="img" aria-label={ghost.name}>
            <title>{ghost.name}</title>
            <rect
              x={ghost.x + MARGIN}
              y={ghost.y + MARGIN}
              width={ghost.w}
              height={ghost.h}
              rx={0.8}
              fill="#0d1420"
              stroke="#8496ad"
              strokeWidth={0.3}
              strokeDasharray="0.9 0.7"
            />
            <g transform={`rotate(-90 ${cx} ${cy})`} fill="#c4d0e0" fontSize={1.7} textAnchor="middle">
              <text x={cx} y={cy - 0.5}>{ghost.lines[0]}</text>
              <text x={cx} y={cy + 2}>{ghost.lines[1]}</text>
            </g>
          </g>
        );
      })()}
      {/* Orientation, two lines. */}
      <text x={MARGIN} y={H + 2.6} fill="#8496ad" fontSize={1.7} letterSpacing={0.3}>
        ABOVE: the cluster. BELOW: one F910 node, opened
      </text>
      <text
        x={MARGIN}
        y={H + 5.2}
        fill={namespaceActive ? "#8fe3f0" : "#8496ad"}
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {caption ?? "ONE NAMESPACE over node pools of like nodes"}
      </text>
    </svg>
    </MapFrame>
  );
}
