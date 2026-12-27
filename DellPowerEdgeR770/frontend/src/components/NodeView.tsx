import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven server floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.
// The host processor module's outline is derived from the region kinds: the
// bar is the bounding box of the processors and memory, the stem is the
// `hpm` region, so the T is data too.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "memory", "hpm", "connector", "scm", "network", "boot", "riser", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that are physically part of the host processor module.
const HPM_KINDS: RegionKind[] = ["cpu", "memory", "hpm"];
const HPM_PAD = 0.9;

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  failed,
  pulled,
  fitted,
}: {
  anatomy: NodeAnatomy;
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
  // Repair traces: a failed part, a part that is out of the chassis (drawn
  // as an empty dashed slot) and its replacement.
  failed?: Set<string>;
  pulled?: Set<string>;
  fitted?: Set<string>;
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
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  // The HPM outline: one box around the processors and memory (the bar of
  // the T) and one around each `hpm` region (the stem).
  const bar = anatomy.regions.filter((r) => r.kind === "cpu" || r.kind === "memory");
  const stems = anatomy.regions.filter((r) => r.kind === "hpm");
  const barBox =
    bar.length > 0
      ? {
          x0: Math.min(...bar.map((r) => r.x)),
          y0: Math.min(...bar.map((r) => r.y)),
          x1: Math.max(...bar.map((r) => r.x + r.w)),
          y1: Math.max(...bar.map((r) => r.y + r.h)),
        }
      : null;
  const hpmLit = anatomy.regions.some(
    (r) => HPM_KINDS.includes(r.kind) && (active?.has(r.id) ?? false),
  );
  const hpmLook = stems[0] ? regionLook?.(stems[0].id) : undefined;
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
      aria-label={`${anatomy.name} floorplan`}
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
      {/* The host processor module, outlined under its parts: the bar of
          the T around the processors and memory, joined to the stem. */}
      <g
        className="hpm-outline"
        pointerEvents="none"
        style={hpmLook ? { opacity: hpmLook.opacity } : undefined}
      >
        {barBox && (
          <rect
            x={barBox.x0 + MARGIN - HPM_PAD}
            y={barBox.y0 + MARGIN - HPM_PAD}
            width={barBox.x1 - barBox.x0 + 2 * HPM_PAD}
            height={barBox.y1 - barBox.y0 + 2 * HPM_PAD}
            rx={1}
            fill="#101a2a"
            stroke={hpmLit ? "var(--accent)" : "#3a4a6b"}
            strokeOpacity={hpmLit ? 0.7 : 0.8}
            strokeWidth={0.22}
            strokeDasharray={hpmLit ? undefined : "1 0.7"}
          />
        )}
        {barBox &&
          stems.map((s) => (
            <rect
              key={s.id}
              x={barBox.x1 + MARGIN + HPM_PAD}
              y={s.y + MARGIN}
              width={Math.max(s.x - barBox.x1 - HPM_PAD, 0)}
              height={s.h}
              fill="#101a2a"
              stroke="none"
            />
          ))}
      </g>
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
        const isOut = pulled?.has(r.id) ?? false;
        const isNew = !isOut && (fitted?.has(r.id) ?? false);
        const isBad = !isOut && (failed?.has(r.id) ?? false);
        const stroke = isSel
          ? "var(--accent)"
          : isBad
            ? "#ff7d8c"
            : isNew
              ? "#74d291"
              : isActive
                ? "var(--accent)"
                : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={
              (isActive ? "an-region region-active" : "an-region") +
              (isOut ? " region-pulled" : "") +
              (isNew ? " region-fitted" : "") +
              (isBad ? " region-failed" : "")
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
              fill={isOut ? "none" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive || isBad || isNew ? 0.5 : 0.25}
              strokeDasharray={isOut ? "1 0.8" : isBad ? "0.6 0.4" : undefined}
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
      {/* Orientation: top-down into the chassis, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — drive bay &amp; fans
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — cards between two power supplies
      </text>
    </svg>
    </MapFrame>
  );
}
