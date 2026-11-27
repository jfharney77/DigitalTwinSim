import type { StackAnatomy, StackRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field — the desk and the two halves of the rack chassis
// are drawn around whatever regions claim them. The `active` set lights
// regions up during session playback, and the two arrows on the link are
// derived from it: they are drawn only while the link and the Ethernet ports
// are both lit, which is exactly when pixels and input are crossing. A region
// of kind `ghost` is drawn dashed and hollow: it marks where a tower would
// stand, and nothing is there.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  desk: "AT THE DESK",
  service: "IN THE RACK — KEEPS IT RUNNING",
  compute: "IN THE RACK — WHAT A SESSION USES",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  display: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  input: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  client: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  ghost: { fill: "#0f1622", stroke: "#3a4658", text: "#5a6b82" },
  link: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  management: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  power: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  cooling: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  nic: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  sender: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  gpu: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  cpu: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  storage: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  display: "#2a3a55",
  input: "#2f3a4a",
  client: "#1d4555",
  ghost: "#0f1622",
  link: "#1d4a45",
  management: "#4a3018",
  power: "#4a3d18",
  cooling: "#4a2a24",
  nic: "#24425e",
  sender: "#3a3355",
  gpu: "#2e3370",
  cpu: "#4a2a4a",
  memory: "#3a2a4a",
  storage: "#1f4a33",
};

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone === "network") continue;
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

export function StackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: StackAnatomy;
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
  const rx = (r: StackRegion) => r.x + MARGIN;
  const ry = (r: StackRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name}: the desk, the network link and the 1U chassis in its rack`}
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
              strokeDasharray={r.kind === "ghost" ? "1.2 0.9" : undefined}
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
        const link = anatomy.regions.find((r) => r.kind === "link");
        const gw = anatomy.regions.find((r) => r.kind === "nic");
        if (!link || !gw || !active?.has(link.id) || !active?.has(gw.id)) return null;
        const x0 = link.x + MARGIN - 4.6;
        const x1 = link.x + link.w + MARGIN + 4.6;
        const yUp = link.y + MARGIN + link.h * 0.8;
        const yDown = link.y + MARGIN + link.h * 0.9;
        return (
          <g className="link-flow" pointerEvents="none">
            <line x1={x0} y1={yUp} x2={x1 - 1} y2={yUp} stroke="var(--accent)" strokeWidth={0.25} strokeDasharray="0.8 0.8" />
            <path d={`M ${x1} ${yUp} l -1.4 -0.8 v 1.6 z`} fill="var(--accent)" />
            <text x={(x0 + x1) / 2} y={yUp - 0.9} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
              input
            </text>
            <line x1={x0 + 1} y1={yDown} x2={x1} y2={yDown} stroke="var(--accent)" strokeWidth={0.7} />
            <path d={`M ${x0} ${yDown} l 1.8 -1.1 v 2.2 z`} fill="var(--accent)" />
            <text x={(x0 + x1) / 2} y={yDown + 2.3} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
              pixels
            </text>
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the desk: input leaves here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the rack: the GPU, the data and the fans are here
      </text>
    </svg>
  );
}
