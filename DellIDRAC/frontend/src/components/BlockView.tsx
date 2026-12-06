import type { Block, RegionKind, SubsystemMap } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven subsystem block-diagram renderer: draws whatever blocks the
// backend sends, so a new controller is data (anatomy.py), not code — same
// principle as the R760 app's ChassisView. The `active` set lights blocks up
// during the bring-up trace playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["soc", "memory", "network", "sideband", "io", "power", "security", "sensor"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for blocks currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A failed block: dark red under a dashed stroke in the error token.
const FAILED_FILL = "#3a1216";

export function BlockView({
  anatomy,
  active,
  failed,
  failedTag = "FAILED",
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: SubsystemMap;
  active?: Set<string>;
  // Failure scenario: blocks drawn in the error colour (--dell-error).
  failed?: Set<string>;
  failedTag?: string;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-block look for the layer peel. Without them the
  // diagram draws exactly as before.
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
  // Block coords are diagram-relative; shift them inside the outline.
  const rx = (r: Block) => r.x + MARGIN;
  const ry = (r: Block) => r.y + MARGIN;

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
      aria-label={`${anatomy.name} subsystem block diagram`}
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
        const isFailed = failed?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the block: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        // 0.62 ≈ glyph advance per unit font.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
        const fontSize = hSize;
        const stroke = isFailed
          ? "var(--dell-error)"
          : isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={
              (isActive ? "an-region region-active" : "an-region") +
              (isFailed ? " region-failed" : "")
            }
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
              fill={
                isFailed
                  ? FAILED_FILL
                  : isActive
                    ? KIND_ACTIVE_FILL[r.kind]
                    : style.fill
              }
              stroke={stroke}
              strokeWidth={isFailed ? 0.7 : isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.6 0.8" : undefined}
            />
            {isFailed && (
              <text
                className="region-failed-tag"
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.2}
                textAnchor="middle"
                // The diagram is dark in both page themes, so the tag takes the
                // dark-theme error red, not the page's (#ce1126 here was 2.9:1).
                fill="#ff7d8c"
                fontSize={Math.min(1.3, r.w / 10)}
                letterSpacing={0.1}
              >
                {failedTag}
              </text>
            )}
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
                fill={
                  isFailed
                    ? "#ff8a92"
                    : isSel || isActive
                      ? "var(--accent)"
                      : style.text
                }
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Orientation: host-facing management buses vs the outside world. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        HOST SIDE — sideband buses
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        OUTSIDE — network &amp; console
      </text>
    </svg>
    </MapFrame>
  );
}
