import type { DeskAnatomy, DeskRegion, RegionKind } from "../types";

// Data-driven desk map: draws whatever regions and wires the backend sends,
// so the layout is data (anatomy.py), not code. The monitor's outline is
// derived from each region's `zone` field and the connectors from the
// anatomy's `wires`. A connector is drawn heavy only while both of its ends
// are lit, so each computer's cables appear as the trace connects it. Panel
// rectangles are tinted with the colour of the computer that owns them, and
// the computer that has the keyboard carries a KB tag.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  monitor: "MONITOR",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  source: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  cable: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  videolink: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  usblink: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  thunderbolt: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  videoin: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  usbup: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  scaler: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  kvm: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  panel: { fill: "#10161f", stroke: "#34465e", text: "#6f8098" },
  backlight: { fill: "#2a2a18", stroke: "#66663a", text: "#b5b56a" },
  hub: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  peripheral: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  network: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  power: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  source: "#2f3a4a",
  cable: "#4a3d18",
  videolink: "#24425e",
  usblink: "#3a2a4a",
  thunderbolt: "#4a3d18",
  videoin: "#24425e",
  usbup: "#3a2a4a",
  scaler: "#2e3370",
  kvm: "#4a2a4a",
  panel: "#1c2a3d",
  backlight: "#45452a",
  hub: "#3a2a4a",
  peripheral: "#24452e",
  network: "#1d4555",
  power: "#4a3018",
};

// One colour per computer: its panel region and its tag share it.
export const SOURCE_COLOR: Record<string, string> = {
  "pc-a": "#c9a94f",
  "pc-b": "#6aa6e0",
  "pc-c": "#6ab585",
  "pc-d": "#c07ac0",
};

const SOURCE_FILL: Record<string, string> = {
  "pc-a": "#3d3418",
  "pc-b": "#1c3350",
  "pc-c": "#1c3d2a",
  "pc-d": "#3d1f3d",
};

const EDGE_COLOR: Record<string, string> = {
  all: "#c9a94f",
  video: "#7aa6d0",
  usb: "#a07ac9",
  power: "#c98a4f",
};

function connectors(anatomy: DeskAnatomy) {
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const out: { a: DeskRegion; b: DeskRegion; path: string }[] = [];
  for (const w of anatomy.wires ?? []) {
    const a = byId.get(w.a);
    const b = byId.get(w.b);
    if (a && b) out.push({ a, b, path: w.path });
  }
  return out;
}

// Join two boxes edge to edge along the horizontal axis, whichever is left.
function ends(a: DeskRegion, b: DeskRegion) {
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: DeskRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "monitor") continue;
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

export function DeskView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  owners,
  ownerText,
  kvmOwner,
}: {
  anatomy: DeskAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Trace mode: which computer owns each panel rectangle, what to print in
  // it, and which computer has the keyboard.
  owners?: Record<string, string>;
  ownerText?: Record<string, string>;
  kvmOwner?: string | null;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: DeskRegion) => r.x + MARGIN;
  const ry = (r: DeskRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} desk map`}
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
      {connectors(anatomy).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "dock-link dock-link-live" : "dock-link"}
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
        const owner = r.kind === "panel" ? owners?.[r.id] : undefined;
        const tint = r.kind === "source" ? SOURCE_COLOR[r.id] : owner && SOURCE_COLOR[owner];
        const label = (owner && ownerText?.[owner]) || r.label;
        const hasKeyboard = r.kind === "source" && kvmOwner === r.id;
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel ? "var(--accent)" : isActive ? tint ?? "var(--accent)" : style.stroke;
        const textFill = isSel ? "var(--accent)" : isActive ? tint ?? "var(--accent)" : style.text;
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
              fill={owner ? SOURCE_FILL[owner] : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
            />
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
                {label}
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
                {label}
              </text>
            )}
            {hasKeyboard && (
              <text
                className="kb-tag"
                x={rx(r) + r.w - 0.8}
                y={ry(r) + r.h - 1}
                textAnchor="end"
                fill={tint ?? "var(--accent)"}
                fontSize={1.5}
                letterSpacing={0.15}
              >
                KEYBOARD
              </text>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        COMPUTERS — only cables in between
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE MONITOR — panel, hub, KVM switch, power
      </text>
    </svg>
  );
}
