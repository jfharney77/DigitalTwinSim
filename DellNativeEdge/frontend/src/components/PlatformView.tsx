import type { PlatformMap, PlatformRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven architecture-diagram renderer: draws whatever regions the
// backend sends, so a bigger estate or a different platform is data
// (anatomy.py), not code — same principle as the CloudIQ twin's
// PlatformView and the hardware twins' ChassisView. The `active` set
// lights regions up during onboarding playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["endpoint", "network", "identity", "orchestrator", "blueprint", "catalog", "policy", "observability"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A failed region: the skin's error token for the outline, and a dark red
// fill and a lightened label so both stay legible on the dark diagram.
const FAILED_FILL = "#3a1014";
const FAILED_TEXT = "#ff8a96";

// A device waiting for an owner: not a failure, so amber rather than red.
const WAITING_STROKE = "#e8b04b";
const WAITING_TEXT = "#f4cd85";

export function PlatformView({
  anatomy,
  active,
  failed,
  waiting,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: PlatformMap;
  active?: Set<string>;
  // Regions that failed (a quarantined endpoint). Drawn in the error colour
  // whether or not the step lights them, because a quarantine persists.
  failed?: Set<string>;
  // Regions powered and connected with no owner yet (the missing voucher).
  waiting?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the diagram draws as before.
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
  const rx = (r: PlatformRegion) => r.x + MARGIN;
  const ry = (r: PlatformRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} architecture diagram`}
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
        const isWaiting = waiting?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? "var(--dell-error)"
          : isWaiting
            ? WAITING_STROKE
            : isSel || isActive
            ? "var(--accent)"
            : style.stroke;
        const textFill = isFailed
          ? FAILED_TEXT
          : isSel || isActive
            ? "var(--accent)"
            : style.text;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={[
              "an-region",
              isActive ? "region-active" : "",
              isFailed ? "region-failed" : "",
              isWaiting ? "region-waiting" : "",
            ]
              .filter(Boolean)
              .join(" ")}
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
              strokeWidth={
                isSel || isActive || isFailed || isWaiting ? 0.5 : 0.25
              }
              strokeDasharray={isFailed || isWaiting ? "1.2 0.7" : undefined}
            />
            {isWaiting && r.h > 6 && (
              <text
                className="region-waiting-tag"
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.2}
                textAnchor="middle"
                fill={WAITING_TEXT}
                fontSize={Math.min(1.3, (r.w - 1) / 9)}
                letterSpacing={0.15}
              >
                NO OWNER YET
              </text>
            )}
            {isFailed && r.h > 6 && (
              <text
                className="region-failed-tag"
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.2}
                textAnchor="middle"
                fill={FAILED_TEXT}
                fontSize={Math.min(1.3, (r.w - 1) / 7)}
                letterSpacing={0.15}
              >
                QUARANTINED
              </text>
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={textFill}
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
                fill={textFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Orientation: the estate on the left, control on the right. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE SITE OF HUNDREDS — four devices, no IT staff
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        CONTROL &amp; INSIGHT — one Orchestrator
      </text>
    </svg>
    </MapFrame>
  );
}
