import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven airflow-map renderer: draws whatever regions the backend sends,
// so the tower is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback, and
// `flow` draws the air: an arrow pointing inward at every lit fan bank and
// outward at every lit vent, its length the airflow as a share of full speed.
// Directions come from each region's kind and position, never from a table,
// so a redrawn map keeps its arrows.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["filter", "fan", "radiator", "cpu", "memory", "board", "gpu", "supply", "vent"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  flow,
}: {
  anatomy: TowerAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // Airflow as a share of full speed, 0..1. Drawn as arrows at fans and vents.
  flow?: number;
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
  const rx = (r: TowerRegion) => r.x + MARGIN;
  const ry = (r: TowerRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} airflow map`}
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
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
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
            ? "var(--accent)"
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
      {flow !== undefined && flow > 0 && airArrows(anatomy, active, flow)}
      {overlay}
      {/* Orientation: air enters on three faces and leaves on the fourth. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FRONT, TOP, BOTTOM — every fan blows in
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — no fan; pressure pushes the air out
      </text>
    </svg>
    </MapFrame>
  );
}

// The air, drawn where it moves. A fan bank's arrow points into the case from
// whichever face the bank sits on; a vent's arrow points out of the rear.
function airArrows(anatomy: TowerAnatomy, active: Set<string> | undefined, flow: number) {
  const share = Math.max(0, Math.min(1, flow));
  const len = 2.5 + 6 * share;
  const arrows: { id: string; x1: number; y1: number; x2: number; y2: number; out: boolean }[] = [];
  for (const r of anatomy.regions) {
    if (active && !active.has(r.id)) continue;
    const cx = r.x + MARGIN + r.w / 2;
    const cy = r.y + MARGIN + r.h / 2;
    if (r.kind === "vent") {
      const x = r.x + MARGIN + r.w;
      arrows.push({ id: r.id, x1: x - 1, y1: cy, x2: x - 1 + len * 0.5, y2: cy, out: true });
    } else if (r.kind === "fan") {
      if (r.h > r.w) {
        // tall bank on the front face: blows toward the rear
        const x = r.x + MARGIN + r.w;
        arrows.push({ id: r.id, x1: x + 0.6, y1: cy, x2: x + 0.6 + len, y2: cy, out: false });
      } else if (r.y < anatomy.height / 2) {
        // roof bank: blows down, drawn below the radiator it blows through
        const y = r.y + MARGIN + r.h;
        arrows.push({ id: r.id, x1: cx, y1: y + 5.4, x2: cx, y2: y + 5.4 + len * 0.4, out: false });
      } else {
        // floor bank: blows up
        const y = r.y + MARGIN;
        arrows.push({ id: r.id, x1: cx, y1: y - 0.6, x2: cx, y2: y - 0.6 - len * 0.6, out: false });
      }
    }
  }
  return (
    <g className="air-arrows" pointerEvents="none">
      <defs>
        <marker id="air-head" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto">
          <path d="M0,0 L6,3 L0,6 z" fill="var(--accent)" />
        </marker>
      </defs>
      {arrows.map((a) => (
        <line
          key={a.id}
          x1={a.x1}
          y1={a.y1}
          x2={a.x2}
          y2={a.y2}
          stroke="var(--accent)"
          strokeWidth={0.45}
          markerEnd="url(#air-head)"
        />
      ))}
    </g>
  );
}
