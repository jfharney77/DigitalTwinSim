import type { PuckAnatomy, PuckRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. The room's outline and the puck's
// are derived from each region's `zone` field. A link is drawn dashed until
// both of its ends are lit, solid while both are lit, and heavy in the
// accent colour while sound or charge is moving along it at this step. The
// battery block carries the charge left.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Outlines: the room is drawn as part of the system, beside the puck.
const OUTLINES: { label: string; zones: string[]; pad: number }[] = [
  { label: "THE ROOM", zones: ["room"], pad: 1.4 },
  { label: "SPEAKERPHONE", zones: ["puck"], pad: 2.2 },
  { label: "ON THE DESK", zones: ["desk"], pad: 1.4 },
];

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["charger", "battery", "soc", "driver", "mode", "model", "usb", "host", "room", "remote"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  charge: "#c9a94f",
  supply: "#c9a94f",
  radio: "#6fb7c9",
  sound: "#8fd0a0",
  echo: "#c97a6a",
  signal: "#8f8fe0",
  call: "#6fb7c9",
};

// What the battery block shows of the trace's current step.
export interface BatteryGauge {
  batteryPct: number;
  seatsInRange: number;
  seatsInsideCritical: number;
  seatsTotal: number;
}

// Join two boxes edge to edge: top to bottom when one is above the other in
// the same column, otherwise along the horizontal axis, whichever is left.
function ends(a: PuckRegion, b: PuckRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  if (a.x < b.x + b.w && b.x < a.x + a.w) {
    const [t, u] = a.y <= b.y ? [a, b] : [b, a];
    const x = (Math.max(t.x, u.x) + Math.min(t.x + t.w, u.x + u.w)) / 2;
    return { x1: x, y1: t.y + t.h, x2: x, y2: u.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function outlineBox(regions: PuckRegion[], zones: string[]) {
  const rs = regions.filter((r) => zones.includes(r.zone));
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function PuckView({
  anatomy,
  active,
  flow,
  gauge,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: PuckAnatomy;
  active?: Set<string>;
  // Region ids charge is moving between at this step (a subset of active).
  flow?: Set<string>;
  // The battery's level at this step; absent on pages with no trace.
  gauge?: BatteryGauge | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r] as const));
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: PuckRegion) => r.x + MARGIN;
  const ry = (r: PuckRegion) => r.y + MARGIN;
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
      aria-label={
        gauge
          ? `${anatomy.name} map: the room on the left, the speakerphone in the middle, the desk and the far end on the right. ${
              gauge.seatsTotal > 0
                ? `${gauge.seatsInRange} of ${gauge.seatsTotal} seats are inside Dell's pickup range and ${gauge.seatsInsideCritical} of ${gauge.seatsTotal} are inside the room's critical distance, by the twin's estimate. `
                : ""
            }The battery holds ${gauge.batteryPct.toFixed(0)} percent.`
          : `${anatomy.name} map`
      }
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
      {OUTLINES.map(({ label, zones, pad }) => {
        const b = outlineBox(anatomy.regions, zones);
        if (!b) return null;
        return (
          <g key={label} className="zone-outline">
            <rect
              x={b.x0 + MARGIN - pad}
              y={b.y0 + MARGIN - pad}
              width={b.x1 - b.x0 + 2 * pad}
              height={b.y1 - b.y0 + 2 * pad}
              rx={1.2}
              fill="#111a28"
              stroke="#34465e"
              strokeWidth={0.3}
              strokeDasharray="1 0.6"
            />
            <text
              x={b.x0 + MARGIN - pad + 0.6}
              y={b.y1 + MARGIN + pad + 1.6}
              fill="#8494aa"
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {label}
            </text>
          </g>
        );
      })}
      {anatomy.links.map((link) => {
        const a = byId.get(link.a);
        const b = byId.get(link.b);
        if (!a || !b) return null;
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const carrying = (flow?.has(a.id) ?? false) && (flow?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={carrying ? "puck-link puck-link-flow" : live ? "puck-link puck-link-live" : "puck-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={carrying ? "var(--accent)" : live ? LINK_COLOR[link.kind] ?? "#8f8fe0" : "#2a3648"}
            strokeWidth={carrying ? 0.7 : live ? 0.35 : 0.2}
            strokeDasharray={live || carrying ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const level = r.id === "battery" && gauge ? gauge : null;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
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
            {level && (
              <g className="battery-gauge">
                <rect
                  x={rx(r) + 1.2}
                  y={ry(r) + r.h - 3.4}
                  width={r.w - 2.4}
                  height={1.8}
                  rx={0.4}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.2}
                />
                <rect
                  className="battery-gauge-level"
                  x={rx(r) + 1.4}
                  y={ry(r) + r.h - 3.2}
                  width={(r.w - 2.8) * (level.batteryPct / 100)}
                  height={1.4}
                  fill="var(--accent)"
                  opacity={0.8}
                />
                <text
                  className="battery-gauge-text"
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 4.4}
                  textAnchor="middle"
                  fill={isSel || isActive ? "var(--accent)" : style.text}
                  fontSize={1.4}
                  letterSpacing={0.1}
                >
                  {level.batteryPct.toFixed(0)} % left
                </text>
              </g>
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
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        THE ROOM: the twin's estimates
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        THE DEVICE: Dell's figures
      </text>
    </svg>
    </MapFrame>
  );
}
