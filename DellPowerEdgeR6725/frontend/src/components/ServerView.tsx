import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback;
// `absent` draws parts this order does not fit (the coolant tubes of an air
// build) dotted and faint; `liquid` draws the coolant path from each cold
// plate to the rear, and `airShare` (0 to 1, the trace's heat to air over the
// draw) sets how strongly the front-to-rear air arrows are drawn. Both paths
// are derived from region kinds, so a redrawn map keeps them.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cpu", "coldplate", "coolant", "dimm", "cooling", "storage", "boot", "network", "management", "riser", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function centre(r: ServerRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  absent,
  liquid,
  airShare,
}: {
  anatomy: ServerAnatomy;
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
  // Regions this order does not fit: drawn dotted and faint.
  absent?: Set<string>;
  // DLC modules are fitted: draw the coolant path to the rear.
  liquid?: boolean;
  // Heat to air over system watts at this step (0 to 1); 0 draws no arrows.
  airShare?: number;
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
  const rx = (r: ServerRegion) => r.x + MARGIN;
  const ry = (r: ServerRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} block map`}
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
        const isAbsent = absent?.has(r.id) ?? false;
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
                    opacity: look.opacity * (isAbsent ? 0.4 : 1),
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : isAbsent
                  ? { opacity: 0.4 }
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
              strokeDasharray={isAbsent ? "0.6 0.6" : undefined}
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
      {(airShare ?? 0) > 0 && airArrows(anatomy, airShare ?? 0)}
      {liquid && coolantPath(anatomy)}
      {/* Orientation: air comes in at the front (bottom), leaves at the rear (top). */}
      <text x={MARGIN} y={H + 2.6} fill="#8a9bb2" fontSize={1.7} letterSpacing={0.3}>
        BOTTOM: the front, where air comes in
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8a9bb2"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        TOP: the rear, where air and coolant leave
      </text>
    </svg>
    </MapFrame>
  );
}

// Air enters through the drive bays at the front (the bottom of the map) and
// leaves at the rear (the top). Three arrows, drawn more strongly the larger
// the share of the heat the air carries at this step.
function airArrows(anatomy: ServerAnatomy, share: number) {
  const front = anatomy.regions.find((r) => r.kind === "storage");
  const rear = anatomy.regions.find((r) => r.kind === "power");
  if (!front || !rear) return null;
  const y0 = front.y + front.h + MARGIN - 0.6;
  const y1 = rear.y + MARGIN + 0.6;
  const xs = [0.12, 0.5, 0.88].map((f) => MARGIN + anatomy.width * f);
  const opacity = 0.25 + 0.6 * Math.min(1, Math.max(0, share));
  return (
    <g className="air-path" pointerEvents="none" opacity={opacity}>
      {xs.map((x) => (
        <g key={x}>
          <path
            d={`M ${x} ${y0} L ${x} ${y1}`}
            fill="none"
            stroke="#7fb2e5"
            strokeWidth={0.35}
            strokeDasharray="1.2 1.2"
          />
          <path
            d={`M ${x - 1} ${y1 + 1.4} L ${x} ${y1} L ${x + 1} ${y1 + 1.4}`}
            fill="none"
            stroke="#7fb2e5"
            strokeWidth={0.35}
          />
        </g>
      ))}
    </g>
  );
}

// The coolant path of a DLC build: from each cold plate up into the tube
// route and out of the rear. Derived from region kinds.
function coolantPath(anatomy: ServerAnatomy) {
  const tubes = anatomy.regions.find((r) => r.kind === "coolant");
  const plates = anatomy.regions.filter((r) => r.kind === "coldplate");
  if (!tubes || plates.length === 0) return null;
  const ty = tubes.y + tubes.h / 2 + MARGIN;
  const exitX = tubes.x + MARGIN + 1.5;
  return (
    <g className="coolant-path" pointerEvents="none">
      {plates.map((p) => {
        const c = centre(p);
        return (
          <path
            key={p.id}
            d={`M ${c.x} ${c.y} L ${c.x} ${ty} L ${exitX} ${ty} L ${exitX} ${MARGIN}`}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={0.6}
          />
        );
      })}
    </g>
  );
}
