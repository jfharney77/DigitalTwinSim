import type { ChassisAnatomy, ChassisRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven chassis floorplan renderer: draws whatever regions the backend
// sends, so new appliances are data (anatomy.py), not code — same principle
// as the GPU app's AnatomyView. The `active` set lights regions up during
// the power-on trace playback.

const MARGIN = 2.5; // chassis outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "nvram", "cpu", "memory", "io", "power", "cooling", "battery", "management", "board"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying power/activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ChassisView({
  anatomy,
  active,
  failed,
  selected,
  highlighted,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: ChassisAnatomy;
  active?: Set<string>;
  // Failure scenarios: regions that are down at this step. Drawn in the error
  // colour with a dashed outline, so the state does not rest on hue alone.
  failed?: Set<string>;
  selected?: string | null;
  // PhotoKey: the region pointed at in the photo beside this map. Outlined
  // like a selection, but it is not one — a click still pins or unpins.
  highlighted?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the floorplan draws as before.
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
  // Region coords are chassis-relative; shift them inside the outline.
  const rx = (r: ChassisRegion) => r.x + MARGIN;
  const ry = (r: ChassisRegion) => r.y + MARGIN;
  // The full view is W x (H + 4): the outline plus the orientation labels.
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
      aria-label={`${anatomy.name} chassis floorplan`}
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
        const isLit = r.id === highlighted;
        const isFailed = failed?.has(r.id) ?? false;
        const isActive = !isFailed && (active?.has(r.id) ?? false);
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks (drive slots, fan packs),
        // else tooltip only. 0.62 ≈ glyph advance per unit font.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        // Short, squat blocks (the NVRAM slots under the drive bay) fit
        // neither way on one line — split the label at its middle space.
        const words = r.label.split(" ");
        const cut = Math.ceil(words.length / 2);
        const lines =
          words.length > 1
            ? [words.slice(0, cut).join(" "), words.slice(cut).join(" ")]
            : [];
        const tSize = lines.length
          ? Math.min(
              1.9,
              r.h * 0.22,
              (r.w - 1.6) /
                (Math.max(lines[0].length, lines[1].length) * 0.62),
            )
          : 0;
        const showTwoLine = !showLabel && !showVLabel && tSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? "var(--dell-error)"
          : isSel || isLit || isActive
            ? "var(--accent)"
            : style.stroke;
        const labelFill = isFailed
          ? "var(--region-failed-text)"
          : isSel || isLit || isActive
            ? "var(--accent)"
            : style.text;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={
              isFailed
                ? "an-region region-failed"
                : isActive
                  ? "an-region region-active"
                  : "an-region"
            }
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
              fill={
                isFailed
                  ? "var(--region-failed-fill)"
                  : isActive
                    ? KIND_ACTIVE_FILL[r.kind]
                    : style.fill
              }
              stroke={stroke}
              strokeWidth={isLit ? 0.9 : isSel || isLit || isActive || isFailed ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.2 0.8" : undefined}
            >
              {isFailed && <title>{`${r.label}: down`}</title>}
            </rect>
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={labelFill}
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
                fill={labelFill}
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
                fill={labelFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Orientation: drive bay / bezel end vs node canister / cabling end. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FRONT — NVMe drive bay
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — node canisters &amp; I/O
      </text>
    </svg>
    </MapFrame>
  );
}
