import type { PipelineAnatomy, StageRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven click-to-photon map: draws whatever regions the backend sends,
// so the layout is data (anatomy.py), not code. The PC's outline is derived
// from each region's `zone` field, and the connectors are derived from region
// *kinds*: the click's path from the mouse to the display, the pacer's hold
// on the input sample, and Frame Warp's side path from the GPU to scanout. A
// connector is drawn heavy only while both of its ends are lit. The render
// queue and Frame Warp are drawn dashed: the first because the trace never
// puts a frame in it, the second because it had not been released.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  pc: "PC",
};

// Kinds drawn with a dashed outline.
const DASHED: Partial<Record<RegionKind, boolean>> = { queue: true, warp: true };

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["peripheral", "input", "pacer", "simulation", "submission", "driver", "queue", "gpu", "warp", "scanout", "display", "markers"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// Which kinds are wired to which. The path is the click's own route; the
// queue is skipped by a direct driver-to-GPU edge, which is the one the
// trace lights.
const EDGES: { from: RegionKind; to: RegionKind; path: "click" | "pace" | "warp" }[] = [
  { from: "peripheral", to: "input", path: "click" },
  { from: "input", to: "simulation", path: "click" },
  { from: "simulation", to: "submission", path: "click" },
  { from: "submission", to: "driver", path: "click" },
  { from: "driver", to: "queue", path: "click" },
  { from: "queue", to: "gpu", path: "click" },
  { from: "driver", to: "gpu", path: "click" },
  { from: "gpu", to: "scanout", path: "click" },
  { from: "scanout", to: "display", path: "click" },
  { from: "pacer", to: "input", path: "pace" },
  { from: "gpu", to: "warp", path: "warp" },
];

const EDGE_COLOR = { click: "#c9a94f", pace: "#5ab585", warp: "#6ab585" };

function connectors(regions: StageRegion[]) {
  const out: { a: StageRegion; b: StageRegion; path: "click" | "pace" | "warp" }[] = [];
  for (const e of EDGES) {
    for (const a of regions.filter((r) => r.kind === e.from)) {
      for (const b of regions.filter((r) => r.kind === e.to)) {
        out.push({ a, b, path: e.path });
      }
    }
  }
  return out;
}

// Join two boxes edge to edge: vertically when one sits over the other,
// otherwise along the horizontal axis. A link that has to pass over a block
// in between (driver to GPU, over the queue) runs along the top of the row.
function ends(a: StageRegion, b: StageRegion, skip: boolean) {
  const overlapX = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  if (overlapX > 0) {
    const [t, u] = a.y <= b.y ? [a, b] : [b, a];
    const x = Math.max(a.x, b.x) + overlapX / 2;
    return { x1: x, y1: t.y + t.h, x2: x, y2: u.y, lift: 0 };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  if (skip) {
    // A bracket over the block in between: up from the left box's top,
    // across, and down to the right box's top.
    const y = Math.max(l.y, r.y);
    return { x1: l.x + l.w / 2, y1: y, x2: r.x + r.w / 2, y2: y, lift: 1.6 };
  }
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2, lift: 0 };
}

function zoneBoxes(regions: StageRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "pc") continue;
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

export function PipelineView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  scanoutCaption,
}: {
  anatomy: PipelineAnatomy;
  // Two short lines under the scanout box when a monitor is chosen: its
  // derived time to mid-screen (ledgerQuery.ts). Null draws the map as before.
  scanoutCaption?: [string, string] | null;
  active?: Set<string>;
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
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: StageRegion) => r.x + MARGIN;
  const ry = (r: StageRegion) => r.y + MARGIN;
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
      {connectors(anatomy.regions).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b, a.kind === "driver" && b.kind === "gpu");
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <polyline
            key={`${a.id}-${b.id}`}
            className={live ? "stage-link stage-link-live" : "stage-link"}
            fill="none"
            points={
              p.lift
                ? `${p.x1 + MARGIN},${p.y1 + MARGIN} ${p.x1 + MARGIN},${p.y1 + MARGIN - p.lift} ` +
                  `${p.x2 + MARGIN},${p.y2 + MARGIN - p.lift} ${p.x2 + MARGIN},${p.y2 + MARGIN}`
                : `${p.x1 + MARGIN},${p.y1 + MARGIN} ${p.x2 + MARGIN},${p.y2 + MARGIN}`
            }
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : p.lift && !live ? 0 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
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
              strokeDasharray={DASHED[r.kind] ? "0.9 0.6" : undefined}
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
      {(() => {
        const box = scanoutCaption ? anatomy.regions.find((r) => r.id === "scanout") : null;
        if (!scanoutCaption || !box) return null;
        const cx = rx(box) + box.w / 2;
        const y = ry(box) + box.h;
        return (
          <g
            className="scanout-caption"
            role="img"
            aria-label={`Scanout to mid-screen on the chosen monitor: ${scanoutCaption[0]}, an estimate.`}
            opacity={regionLook?.(box.id).opacity ?? 1}
          >
            <text x={cx} y={y + 2.1} textAnchor="middle" fill="#c5d1e0" fontSize={1.35}>
              {scanoutCaption[0]}
            </text>
            <text x={cx} y={y + 3.8} textAnchor="middle" fill="#8494aa" fontSize={1.1}>
              {scanoutCaption[1]}
            </text>
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        CLICK — the switch closes
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        PHOTONS — the pixels change
      </text>
    </svg>
    </MapFrame>
  );
}
