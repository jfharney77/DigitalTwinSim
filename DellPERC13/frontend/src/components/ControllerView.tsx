import type { ControllerAnatomy, ControllerRegion, RegionKind } from "../types";

// Data-driven block map: draws whatever regions the backend sends, so the
// layout is data (anatomy.py), not code. The controller's outline is derived
// from each region's `zone` field, and the connectors are derived from region
// *kinds*: the data path from the host across the link, through the
// RAID-on-chip and the backplane to the drives; the cache above the chip; the
// save path from cache to flash; and the two power feeds. A connector is drawn
// heavy only while both of its ends are lit, so the save path appears exactly
// when the trace takes it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  controller: "PERC H975i",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  host: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  management: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  power: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  link: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  roc: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  cache: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  flash: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  energy: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  backplane: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  drive: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  host: "#2f3a4a",
  management: "#24452e",
  power: "#4a3018",
  link: "#4a3d18",
  roc: "#2e3370",
  cache: "#24425e",
  flash: "#1f4a33",
  energy: "#4a2a24",
  backplane: "#3a2a4a",
  drive: "#1d4555",
};

type PathKind = "data" | "power" | "save" | "sideband";

// Which kinds are wired to which.
const EDGES: { from: RegionKind; to: RegionKind; path: PathKind }[] = [
  { from: "host", to: "link", path: "data" },
  { from: "link", to: "roc", path: "data" },
  { from: "roc", to: "cache", path: "data" },
  { from: "roc", to: "backplane", path: "data" },
  { from: "backplane", to: "drive", path: "data" },
  { from: "cache", to: "flash", path: "save" },
  { from: "power", to: "roc", path: "power" },
  { from: "energy", to: "roc", path: "power" },
  { from: "management", to: "roc", path: "sideband" },
];

const EDGE_COLOR: Record<PathKind, string> = {
  data: "#8f8fe0",
  power: "#c98a4f",
  save: "#5ab585",
  sideband: "#8a9ab5",
};

function connectors(regions: ControllerRegion[]) {
  const out: { a: ControllerRegion; b: ControllerRegion; path: PathKind }[] = [];
  for (const e of EDGES) {
    for (const a of regions.filter((r) => r.kind === e.from)) {
      for (const b of regions.filter((r) => r.kind === e.to)) {
        out.push({ a, b, path: e.path });
      }
    }
  }
  return out;
}

// Join two boxes edge to edge: vertically when one sits above the other and
// they share a span of x, otherwise along the horizontal axis.
function ends(a: ControllerRegion, b: ControllerRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const x0 = Math.max(a.x, b.x);
  const x1 = Math.min(a.x + a.w, b.x + b.w);
  if (x1 - x0 > 1) {
    const [t, u] = a.y <= b.y ? [a, b] : [b, a];
    const x = (x0 + x1) / 2;
    return { x1: x, y1: t.y + t.h, x2: x, y2: u.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: ControllerRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "controller") continue;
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

export function ControllerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: ControllerAnatomy;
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
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ControllerRegion) => r.x + MARGIN;
  const ry = (r: ControllerRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} block map`}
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
            fill="#5a6b82"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[zone] ?? zone.toUpperCase()}
          </text>
        </g>
      ))}
      {connectors(anatomy.regions).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "path-link path-link-live" : "path-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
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
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        SERVER — where the writes come from
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        DRIVES — where every write must end up
      </text>
    </svg>
  );
}
