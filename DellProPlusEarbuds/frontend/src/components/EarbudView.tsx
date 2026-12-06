import type { EarbudAnatomy, EarbudRegion, HostLink, HostStatus, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. The earbuds' outline is derived from
// each region's `zone` field. A link is drawn dashed until both of its ends
// are lit, solid while both are lit, and heavy in the accent colour while it
// is on the path of the one host that is heard. Several hosts can be lit at
// once; only one path is ever heavy.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  earbuds: "EARBUDS",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["host", "usb", "radio", "soc", "driver", "mode", "model", "charger", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  receiver: "#8f8fe0",
  bluetooth: "#6fb7c9",
  downlink: "#c9a94f",
  uplink: "#c97a6a",
  usb: "#8f8fe0",
};

const STATUS_LABEL: Record<HostStatus, string> = {
  paired: "paired, no link",
  connected: "connected, silent",
  playing: "playing, heard",
  paused: "paused",
  ringing: "ringing",
  "in-call": "in call, heard",
};

// Join two boxes edge to edge along the horizontal axis, whichever is left.
function ends(a: EarbudRegion, b: EarbudRegion) {
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: EarbudRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "earbuds") continue;
    const b = boxes.get(r.zone);
    boxes.set(
      r.zone,
      b
        ? {
            x0: Math.min(b.x0, r.x),
            y0: Math.min(b.y0, r.y),
            x1: Math.max(b.x1, r.x + r.w),
            y1: Math.max(b.y1, r.y + r.h),
          }
        : { x0: r.x, y0: r.y, x1: r.x + r.w, y1: r.y + r.h },
    );
  }
  return [...boxes.entries()];
}

export function EarbudView({
  anatomy,
  active,
  heard,
  hosts,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: EarbudAnatomy;
  active?: Set<string>;
  // Region ids on the path of the one host that is heard (a subset of active).
  heard?: Set<string>;
  // Per-host status at the current step, drawn under each host's name.
  hosts?: HostLink[];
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
  const statusOf = new Map((hosts ?? []).map((h) => [h.id, h] as const));
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: EarbudRegion) => r.x + MARGIN;
  const ry = (r: EarbudRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} map`}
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
      {zoneBoxes(anatomy.regions).map(([zone, b]) => (
        <g key={zone} className="zone-outline">
          <rect
            x={b.x0 + MARGIN - ZONE_PAD}
            y={b.y0 + MARGIN - ZONE_PAD}
            width={b.x1 - b.x0 + 2 * ZONE_PAD}
            height={b.y1 - b.y0 + 2 * ZONE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - ZONE_PAD + 0.6}
            y={b.y0 + MARGIN - ZONE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[zone] ?? zone.toUpperCase()}
          </text>
        </g>
      ))}
      {anatomy.links.map((link) => {
        const a = byId.get(link.a);
        const b = byId.get(link.b);
        if (!a || !b) return null;
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const carrying = (heard?.has(a.id) ?? false) && (heard?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={carrying ? "ear-link ear-link-heard" : live ? "ear-link ear-link-live" : "ear-link"}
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
        const host = statusOf.get(r.id);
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
            {host && r.h >= 8 && (
              <text
                className="ear-host-status"
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={host.heard ? "var(--accent)" : style.text}
                fontSize={1.25}
                letterSpacing={0.1}
              >
                {STATUS_LABEL[host.status]}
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
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        HOSTS: paired, connected, or heard
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        EARBUDS: one host heard at a time
      </text>
    </svg>
    </MapFrame>
  );
}
