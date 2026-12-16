import type { DevicePort } from "../devices";
import type { ChassisAnatomy, ChassisRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven switch floorplan renderer: draws whatever regions the backend
// sends, so a new switch is data (anatomy.py), not code — same principle as
// the R760 app's ChassisView. The `active` set lights regions up during the
// boot trace playback.

const MARGIN = 2.5; // chassis outline padding, in the anatomy's own units

// The reload scenario's strip of powered devices, under the chassis.
const STRIP_H = 9;
const DEVICE_STYLE = {
  up: { fill: "#10331f", stroke: "#4fbf7f", text: "#c9f2da" },
  booting: { fill: "#3a2c0c", stroke: "#e0a83a", text: "#ffe2a6" },
  dark: { fill: "#161b24", stroke: "#4a5568", text: "#aab6c8" },
} as const;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["ports", "uplink", "poe", "asic", "cpu", "mgmt", "cooling", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying power/activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  devices,
}: {
  anatomy: ChassisAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Guided tour: a camera box in map coordinates, and per-region opacity /
  // offset for the layer peel. Without them the view draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  devices?: DevicePort[];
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

  // The whole-map camera reproduces the default viewBox exactly, so the
  // tour's first frame does not jump.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4 + (devices ? STRIP_H : 0)}`;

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
        const isActive = active?.has(r.id) ?? false;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        // 0.62 ≈ glyph advance per unit font.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.0;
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
      {/* Orientation: front port/console face vs rear power/uplink face. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FRONT — access ports &amp; console
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — power, fans &amp; 100G uplinks
      </text>
      {devices && (
        <g className="device-strip">
          {devices.map((d, i) => {
            const slot = (W - 2 * MARGIN) / devices.length;
            const x = MARGIN + i * slot;
            const y = H + 4.2;
            const st = DEVICE_STYLE[d.status];
            return (
              <g key={d.port} className={`device device-${d.status}`}>
                <title>{`port ${d.port}: ${d.name}, ${d.status}`}</title>
                <rect
                  x={x + 0.3}
                  y={y}
                  width={slot - 0.6}
                  height={STRIP_H - 4.2}
                  rx={0.6}
                  fill={st.fill}
                  stroke={st.stroke}
                  strokeWidth={0.25}
                />
                <text x={x + slot / 2} y={y + 2} textAnchor="middle" fill={st.text} fontSize={1.6}>
                  {d.name}
                </text>
                <text x={x + slot / 2} y={y + 3.9} textAnchor="middle" fill={st.text} fontSize={1.6}>
                  {d.status}
                </text>
              </g>
            );
          })}
        </g>
      )}
    </svg>
    </MapFrame>
  );
}
