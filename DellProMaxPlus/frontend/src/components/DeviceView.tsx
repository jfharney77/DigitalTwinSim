import type { DeviceAnatomy, DeviceRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven inference-path renderer: draws whatever regions the backend
// sends, so a different card or a different machine is data (anatomy.py),
// not code — same principle as the other twins' ChassisView/RackView/
// FabricView. The `active` set lights regions up during playback.
//
// The one piece of derived geometry is the weights path: storage → link →
// AI memory, found by region kind rather than by id, and drawn heavier
// while the link is actually carrying traffic. That path is the subject of
// the whole twin, so it has to be visible — and it has to be visibly quiet
// for every step after load.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["host", "memory", "storage", "link", "npu", "aimemory", "thermal", "power", "runtime"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function DeviceView({
  anatomy,
  active,
  selected,
  linkBusy,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
}: {
  anatomy: DeviceAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // True while weights are actually crossing the boundary — the one phase
  // where the path is a bandwidth story rather than a quiet line.
  linkBusy?: boolean;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the weights path and under the blocks (the FlowLayer's markers).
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
  const rx = (r: DeviceRegion) => r.x + MARGIN;
  const ry = (r: DeviceRegion) => r.y + MARGIN;

  // The weights path, derived from region kinds so it survives a redraw of
  // the map: model file → boundary → the memory it will live in.
  const byKind = (k: RegionKind) => anatomy.regions.find((r) => r.kind === k);
  const src = byKind("storage");
  const strip = byKind("link");
  const dest = byKind("aimemory");
  const midY = (r: DeviceRegion) => ry(r) + r.h / 2;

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
      aria-label={`${anatomy.name} inference path`}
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

      {/* The weights path, drawn under the blocks. Heavy while loading,
          faint afterwards — the visual form of "it only crosses once". */}
      {src && strip && dest && (
        <g
          stroke={linkBusy ? "var(--accent)" : "#2b3950"}
          strokeWidth={linkBusy ? 0.7 : 0.25}
          strokeDasharray={linkBusy ? undefined : "1.4 1.2"}
          fill="none"
        >
          <path
            d={`M ${rx(src) + src.w} ${midY(src)}
                L ${rx(strip)} ${midY(src)}
                M ${rx(strip) + strip.w} ${midY(dest)}
                L ${rx(dest)} ${midY(dest)}`}
          />
          <line
            x1={rx(strip) + strip.w / 2}
            y1={midY(src)}
            x2={rx(strip) + strip.w / 2}
            y2={midY(dest)}
          />
        </g>
      )}

      {overlay}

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
      {/* Orientation: the boundary the weights cross exactly once. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        HOST ← the model at rest
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        CARD → the model resident
      </text>
    </svg>
    </MapFrame>
  );
}
