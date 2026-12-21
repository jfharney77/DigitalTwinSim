import type { ClusterAnatomy, ClusterRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven cluster renderer: draws whatever regions the backend sends, so
// a bigger cluster is data (anatomy.py), not code — same principle as the
// other twins' ChassisView/RackView/FabricView. The `active` set lights
// regions up during playback.
//
// One region gets special treatment, keyed on kind rather than id: the
// `namespace` region. It is the only shape in the map that spans every node,
// and it is the twin's whole argument — one file system, no volumes — so it
// is drawn as a single continuous band with its own fill and, when active, a
// soft glow. Everything else belongs to a node or sits in a band; the
// namespace refuses to be partitioned and the drawing has to say so.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["node", "media", "protocol", "interconnect", "namespace", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ClusterView({
  anatomy,
  active,
  selected,
  rebalancing,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  nodeUsedTb,
  nodeCapacityTb,
  fecShare,
}: {
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // True while the cluster redistributes data onto a new node — draws the
  // node-to-node redistribution links across the interconnect.
  rebalancing?: boolean;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates, and a per-region
  // look (ghosting + peel offset). Without them the map draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Per-node fill gauges, both from the trace state and keyed by node region
  // id: terabytes held and raw capacity. A node missing from either has no
  // gauge. Without them the map draws exactly as before.
  nodeUsedTb?: Record<string, number>;
  nodeCapacityTb?: Record<string, number>;
  // DCI-394: the share of what each node holds that is protection (FEC),
  // 0 to 1, drawn as a band at the foot of every gauge. The twin spreads
  // protection evenly, so one share serves all nodes. Absent: no band.
  fecShare?: number;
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
  const sx = W / anatomy.width;
  const sy = FULL_H / anatomy.height;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), Math.max(lo, hi));
  let viewBox = `0 0 ${W} ${FULL_H}`;
  if (camera) {
    const vw = Math.min(camera.w * sx, W);
    const vh = Math.min(camera.h * sy, FULL_H);
    const vx = clamp(camera.x + camera.w / 2 + MARGIN - vw / 2, 0, W - vw);
    const vy = clamp(camera.y + camera.h / 2 + MARGIN - vh / 2, 0, FULL_H - vh);
    viewBox = `${vx} ${vy} ${vw} ${vh}`;
  }

  const nodes = anatomy.regions.filter((r) => r.kind === "node");
  // Only nodes lit by the trace take part in the rebalance links: before the
  // expansion four light, after it six — the view just paints what the trace
  // says.
  const live = active ? nodes.filter((n) => active.has(n.id)) : nodes;
  // Fill gauges: a node's percentage is its used TB over its own capacity,
  // and the mean is cluster used over cluster capacity. All of it is read
  // from the trace state; nothing here knows how big a node is.
  const gauge = (id: string): { used: number; cap: number; pct: number } | null => {
    const used = nodeUsedTb?.[id];
    const cap = nodeCapacityTb?.[id];
    if (used === undefined || cap === undefined || !(cap > 0)) return null;
    return { used, cap, pct: Math.min(100, Math.max(0, (100 * used) / cap)) };
  };
  const gauged = nodes.map((n) => gauge(n.id)).filter((g) => g !== null);
  const capSum = gauged.reduce((t, g) => t + g.cap, 0);
  const meanPct =
    capSum > 0 ? (100 * gauged.reduce((t, g) => t + g.used, 0)) / capSum : null;
  const namespaceActive = anatomy.regions.some(
    (r) => r.kind === "namespace" && (active?.has(r.id) ?? false),
  );

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} cluster map`}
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
        width={W - 1}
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
        const look = regionLook?.(r.id);
        const regionProps = a11yMap.region(r.id);
        const fill = r.kind === "node" ? gauge(r.id) : null;
        const fillText = fill
          ? `${Math.round(fill.pct)}% full, ${tb(fill.used)} of ${tb(fill.cap)} TB` +
            (meanPct !== null ? `, cluster mean ${Math.round(meanPct)}%` : "") +
            (fecShare && fill.used > 0
              ? `, of which ${tb(fill.used * fecShare)} TB is protection`
              : "")
          : null;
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
            {...regionProps}
            aria-label={
              fillText && regionProps["aria-label"]
                ? `${regionProps["aria-label"]}, ${fillText}`
                : regionProps["aria-label"]
            }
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
            {fill && fillText && (
              <NodeGauge
                id={r.id}
                x={rx(r) + 2.2}
                y={ry(r) + 4.4}
                w={3.2}
                h={r.h - 6.2}
                pct={fill.pct}
                meanPct={meanPct}
                fecShare={fecShare ?? 0}
                title={`${r.label}: ${fillText}`}
              />
            )}
          </g>
        );
      })}
      {/* Rebalance links: node to node, drawn over the node row as arcs.
          All nodes share one baseline, so straight lines would collapse into
          a single stroke hidden behind the blocks. */}
      {rebalancing && (
        <g
          stroke="var(--accent)"
          strokeWidth={0.35}
          fill="none"
          opacity={0.75}
          pointerEvents="none"
        >
          {live.map((a, i) =>
            live.slice(i + 1).map((b) => {
              const y = ry(a) + a.h - 0.8;
              const lift = Math.min(a.h * 0.8, (mid(b) - mid(a)) * 0.3);
              return (
                <path
                  key={`rb-${a.id}-${b.id}`}
                  d={`M ${mid(a)} ${y} Q ${(mid(a) + mid(b)) / 2} ${y - lift} ${mid(b)} ${y}`}
                />
              );
            }),
          )}
        </g>
      )}
      {/* Orientation: what refuses to be partitioned. Two lines — side by
          side the captions overran each other. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        PROTOCOLS ↑ — every node answers every protocol
      </text>
      <text
        x={MARGIN}
        y={H + 5.2}
        fill={namespaceActive ? "#5fc4d4" : "#8494aa"}
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE NAMESPACE — no volume boundaries below it
      </text>
      {fecShare !== undefined && fecShare > 0 && (
        <g className="ns-fec-key" pointerEvents="none">
          <rect
            x={W - MARGIN - 30.5}
            y={H + 1.2}
            width={1.6}
            height={1.6}
            fill="var(--txt-bright)"
            opacity={0.55}
          />
          <text x={W - MARGIN - 28.2} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.1}>
            protection (FEC), {Math.round(1000 * fecShare) / 10}% of each fill
          </text>
        </g>
      )}
    </svg>
    </MapFrame>
  );
}

// Terabytes to at most one decimal, without a trailing ".0".
function tb(v: number): string {
  return String(Math.round(v * 10) / 10);
}

// One node's fill gauge: a track, a bar filled from the bottom to the node's
// percentage, a faint dashed line at the cluster mean, and the percentage in
// figures. It sits inside the node's own <g>, so it is ghosted and peeled
// with the node on a tour. Colours are shared diagram tokens.
function NodeGauge({
  id,
  x,
  y,
  w,
  h,
  pct,
  meanPct,
  fecShare,
  title,
}: {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  pct: number;
  meanPct: number | null;
  fecShare: number;
  title: string;
}) {
  // Offset of the mean line below the top of the track, in map units.
  const meanDy = meanPct === null ? null : h * (1 - meanPct / 100);
  return (
    <g
      className="ns-gauge"
      data-gauge-node={id}
      data-gauge-pct={Math.round(pct)}
    >
      <title>{title}</title>
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={0.4}
        fill="var(--die)"
        stroke="var(--wire)"
        strokeWidth={0.2}
      />
      <rect
        className="ns-gauge-fill"
        x={x}
        y={y}
        width={w}
        height={h}
        rx={0.4}
        fill="var(--mem-active)"
        style={{ transform: `scaleY(${pct / 100})` }}
      />
      {/* The protection band: the foot of the fill, scaled from the same
          origin as the fill so the two move together. */}
      {fecShare > 0 && (
        <rect
          className="ns-gauge-fill ns-gauge-fec"
          data-fec-pct={Math.round(1000 * fecShare) / 10}
          x={x}
          y={y}
          width={w}
          height={h}
          rx={0.4}
          fill="var(--txt-bright)"
          opacity={0.55}
          style={{ transform: `scaleY(${(pct / 100) * fecShare})` }}
        />
      )}
      {meanDy !== null && (
        <line
          className="ns-gauge-mean"
          x1={x - 0.7}
          x2={x + w + 0.7}
          y1={y}
          y2={y}
          style={{ transform: `translate(0px, ${meanDy}px)` }}
          stroke="var(--txt)"
          strokeWidth={0.22}
          strokeDasharray="0.6 0.4"
          opacity={0.7}
        />
      )}
      <text
        x={x + w + 1.3}
        y={y + h / 2 + 0.7}
        fill="var(--txt)"
        fontSize={1.9}
        letterSpacing={0.05}
      >
        {Math.round(pct)}%
      </text>
    </g>
  );
}
