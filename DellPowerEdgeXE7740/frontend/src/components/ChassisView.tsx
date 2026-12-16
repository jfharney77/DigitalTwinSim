import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { PROCESSOR_COLOR, WiringLayer } from "./WiringLayer";
import type { SupplyBar } from "../gridBars";
import { SupplyBarGlyph } from "./SupplyBarGlyph";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven chassis floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "compute", "memory", "network", "storage", "cooling", "power", "management"];

// A failed supply, on the dark diagram (not a theme colour: diagrams stay dark).
const FAILED_STROKE = "#ff8a80";
export const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
export const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ChassisView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  wiring,
  supplyBars,
}: {
  anatomy: ServerAnatomy;
  active?: Set<string>;
  // Regions the current trace step marks as failed (a power supply).
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The wiring view: tint by processor and draw the trunks, lighting the
  // path of each card named in `pair`. Absent, nothing is added.
  wiring?: { pair: string[] };
  // The GPU-zone supplies' ratings, drawn inside their bays (DCI-241).
  // Absent, nothing is added.
  supplyBars?: SupplyBar[];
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
      {/* The two power zones, outlined and titled from the anatomy's data. */}
      {(anatomy.zones ?? []).map((z) => (
        <g key={z.id} aria-hidden="true">
          <rect
            x={z.x + MARGIN - 0.9}
            y={z.y + MARGIN - 0.9}
            width={z.w + 1.8}
            height={z.h + 1.8}
            rx={1.2}
            fill="none"
            stroke="#2c3a4d"
            strokeWidth={0.3}
            strokeDasharray="1.2 0.8"
          />
          <text
            x={z.x + MARGIN}
            y={z.y + MARGIN - 1.8}
            fill="#9fb0c6"
            fontSize={1.9}
            letterSpacing={0.2}
          >
            {z.label}
          </text>
        </g>
      ))}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isFailed = failed?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const bar = supplyBars?.find((b) => b.id === r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? FAILED_STROKE
          : isSel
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
              strokeWidth={isSel || isActive || isFailed ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1 0.7" : undefined}
            />
            {wiring && r.processor != null && (
              // An outline and a solid foot in the processor's colour, so the
              // region's own label keeps its contrast.
              <g aria-hidden="true">
                <rect
                  x={rx(r)}
                  y={ry(r)}
                  width={r.w}
                  height={r.h}
                  rx={0.8}
                  fill="none"
                  stroke={PROCESSOR_COLOR[r.processor]}
                  strokeWidth={wiring.pair.includes(r.id) ? 0.9 : 0.35}
                />
                <rect
                  x={rx(r) + 0.3}
                  y={ry(r) + r.h - 2.5}
                  width={r.w - 0.6}
                  height={2.2}
                  fill={PROCESSOR_COLOR[r.processor]}
                />
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 0.85}
                  textAnchor="middle"
                  fill="#0d1420"
                  fontSize={1.6}
                >
                  P{r.processor}
                </text>
              </g>
            )}
            {bar && (
              <SupplyBarGlyph
                bar={bar}
                x={rx(r)}
                y={ry(r)}
                h={r.h}
                barFill={style.stroke}
                textFill={isSel || isActive ? "var(--accent)" : style.text}
                failedFill={FAILED_STROKE}
              />
            )}
            {isFailed && !bar && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={FAILED_STROKE}
                fontSize={1.7}
                letterSpacing={0.2}
              >
                FAILED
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
      {wiring && (
        <WiringLayer regions={anatomy.regions} pair={wiring.pair} margin={MARGIN} />
      )}
      {/* Orientation: each zone is drawn top-down, front at the top. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        Two views from above, front of the server at the top
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        stylized, not to scale
      </text>
    </svg>
    </MapFrame>
  );
}
