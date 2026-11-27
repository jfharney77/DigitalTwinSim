import type { DeskAnatomy, DeskRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. The chassis outline is derived
// from each region's `zone` field — it is drawn around whatever regions
// claim to be inside the box, and the regions outside it get no outline.
// The `active` set lights regions up during playback, and the dashed power
// path is derived from it and from region kinds: wall to adapter to DC-in
// whenever all three are lit, and USB ports to USB devices whenever both
// are.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  chassis: "INSIDE THE 1.17-LITRE CHASSIS",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  mains: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  adapter: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  peripheral: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  dcin: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  usb: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  video: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  network: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  module: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  regulator: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  soc: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  cooling: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  storage: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  wireless: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  mains: "#2f3a4a",
  adapter: "#4a3018",
  peripheral: "#3a3355",
  dcin: "#4a3d18",
  usb: "#24425e",
  video: "#2a3a55",
  network: "#1d4a45",
  module: "#4a2a4a",
  regulator: "#4a2a24",
  management: "#1d4555",
  soc: "#2e3370",
  cooling: "#1f4a33",
  memory: "#3a2a4a",
  storage: "#2f3a4a",
  wireless: "#24425e",
};

function tileBoxes(regions: DeskRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "chassis") continue;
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
      aria-label={`${anatomy.name}: the wall outlet, the external adapter and USB devices outside the chassis, and the parts inside it`}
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
      {tileBoxes(anatomy.regions).map(([tile, b]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - TILE_PAD}
            y={b.y0 + MARGIN - TILE_PAD}
            width={b.x1 - b.x0 + 2 * TILE_PAD}
            height={b.y1 - b.y0 + 2 * TILE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - TILE_PAD + 0.6}
            y={b.y0 + MARGIN - TILE_PAD - 0.4}
            fill="#5a6b82"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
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
      {(() => {
        const one = (kind: RegionKind) =>
          anatomy.regions.find((r) => r.kind === kind);
        const lit = (r?: DeskRegion) => !!r && (active?.has(r.id) ?? false);
        const mains = one("mains");
        const adapter = one("adapter");
        const jack = one("dcin");
        const ports = one("usb");
        const devices = one("peripheral");
        const cx = (r: DeskRegion) => r.x + MARGIN + r.w / 2;
        const cy = (r: DeskRegion) => r.y + MARGIN + r.h / 2;
        const supply = lit(mains) && lit(adapter) && lit(jack);
        const feeding = lit(ports) && lit(devices);
        if (!supply && !feeding) return null;
        return (
          <g className="power-path" pointerEvents="none">
            {supply && mains && adapter && jack && (
              <>
                <line
                  x1={cx(mains)}
                  y1={mains.y + MARGIN + mains.h}
                  x2={cx(adapter)}
                  y2={adapter.y + MARGIN}
                  stroke="var(--accent)"
                  strokeWidth={0.35}
                  strokeDasharray="0.9 0.7"
                />
                <line
                  x1={adapter.x + MARGIN + adapter.w}
                  y1={cy(adapter)}
                  x2={jack.x + MARGIN - 1.4}
                  y2={cy(jack)}
                  stroke="var(--accent)"
                  strokeWidth={0.6}
                />
                <path
                  d={`M ${jack.x + MARGIN} ${cy(jack)} l -1.6 -1 v 2 z`}
                  fill="var(--accent)"
                />
                <text
                  x={(adapter.x + adapter.w + jack.x) / 2 + MARGIN}
                  y={cy(adapter) - 1.1}
                  textAnchor="middle"
                  fill="var(--accent)"
                  fontSize={1.3}
                  letterSpacing={0.15}
                >
                  19.5 V
                </text>
              </>
            )}
            {feeding && ports && devices && (
              <>
                <line
                  x1={ports.x + MARGIN}
                  y1={cy(ports)}
                  x2={devices.x + MARGIN + devices.w + 1.4}
                  y2={cy(devices)}
                  stroke="var(--accent)"
                  strokeWidth={0.6}
                />
                <path
                  d={`M ${devices.x + MARGIN + devices.w} ${cy(devices)} l 1.6 -1 v 2 z`}
                  fill="var(--accent)"
                />
                <text
                  x={(devices.x + devices.w + ports.x) / 2 + MARGIN}
                  y={cy(devices) - 1.1}
                  textAnchor="middle"
                  fill="var(--accent)"
                  fontSize={1.3}
                  letterSpacing={0.15}
                >
                  USB
                </text>
              </>
            )}
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        OUTSIDE — AC becomes DC here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        THE BOX — laptop parts, one blower
      </text>
    </svg>
  );
}
