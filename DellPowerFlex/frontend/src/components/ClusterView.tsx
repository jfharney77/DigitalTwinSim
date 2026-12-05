import type { ClusterAnatomy, ClusterRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven pool renderer: draws whatever regions the backend sends, so a
// bigger pool is data (anatomy.py), not code — same principle as the other
// twins' ChassisView/RackView/FabricView. The `active` set lights regions up
// during playback.
//
// Two derived link sets carry the architecture, both computed from region
// kinds rather than ids:
//
//   1. Client-to-node paths, drawn always. Every client reaches every node
//      directly, with nothing in between. The absence of a convergence
//      point in this picture *is* the product.
//   2. Node-to-node paths, drawn only while rebuilding. Every surviving
//      node reconstructs a sliver from every other, so the mesh that
//      appears during a rebuild is many-to-many — which is why recovery
//      gets faster as the pool grows.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["client", "network", "coordinator", "node", "protection", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ClusterView({
  anatomy,
  active,
  selected,
  rebuilding,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
}: {
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // True during the rebuild step — draws the many-to-many recovery mesh.
  rebuilding?: boolean;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Both optional;
  // without them the map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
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

  const clients = anatomy.regions.find((r) => r.kind === "client");
  const nodes = anatomy.regions.filter((r) => r.kind === "node");
  // Only nodes still in play take part in the meshes.
  const live = active ? nodes.filter((n) => active.has(n.id)) : nodes;

  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} pool map`}
      onClick={() => onSelect?.(null)}
    >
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

      {/* Client-to-node paths: direct, with nothing in between. */}
      {clients && (
        <g stroke="#2b3950" strokeWidth={0.25} fill="none">
          {live.map((n) => (
            <line
              key={`c-${n.id}`}
              x1={mid(clients)}
              y1={ry(clients) + clients.h}
              x2={mid(n)}
              y2={ry(n)}
            />
          ))}
        </g>
      )}

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        // Too long for one row: split at the middle space onto two rows.
        const words = r.label.split(" ");
        const cut = Math.ceil(words.length / 2);
        const lines = [words.slice(0, cut).join(" "), words.slice(cut).join(" ")];
        const tSize = Math.min(
          1.9,
          r.h * 0.22,
          (r.w - 1.6) / (Math.max(lines[0].length, lines[1].length, 1) * 0.62),
        );
        const showTwoLine =
          !showLabel && words.length > 1 && r.h > 5 && tSize >= 1.05;
        const showVLabel =
          !showLabel && !showTwoLine && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        const look = regionLook?.(r.id);
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            style={
              look
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {r.label}
              </text>
            )}
            {showTwoLine && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 - tSize * 0.25}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={tSize}
                letterSpacing={0.12}
              >
                <tspan x={rx(r) + r.w / 2}>{lines[0]}</tspan>
                <tspan x={rx(r) + r.w / 2} dy={tSize * 1.2}>
                  {lines[1]}
                </tspan>
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* The recovery mesh: every surviving node to every other. Drawn over
          the node blocks as arcs through their lower halves — node centres
          share one row, so straight lines would collapse onto a single
          hidden edge. */}
      {rebuilding && (
        <g
          stroke="var(--accent)"
          strokeWidth={0.35}
          fill="none"
          opacity={0.75}
          pointerEvents="none"
        >
          {live.map((a, i) =>
            live.slice(i + 1).map((b) => {
              const y = ry(a) + a.h * 0.5;
              const sag = Math.min(a.h * 0.42, 1.5 + Math.abs(mid(b) - mid(a)) * 0.12);
              return (
                <path
                  key={`r-${a.id}-${b.id}`}
                  d={`M ${mid(a)} ${y} Q ${(mid(a) + mid(b)) / 2} ${y + 2 * sag} ${mid(b)} ${y}`}
                />
              );
            }),
          )}
        </g>
      )}
      {overlay}
      {/* Orientation: what is missing between these two bands. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        CLIENTS ↑ — each holds the map
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        NODES ↓ — no controller between them
      </text>
    </svg>
    </MapFrame>
  );
}
