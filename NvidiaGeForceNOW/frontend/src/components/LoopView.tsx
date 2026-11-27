import type { StackAnatomy, StackRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field: the device, the network and the rig are drawn
// around whatever regions claim them. The `active` set lights regions up
// during playback, and the two arrows are derived from it: the input arrow is
// drawn on the uplink while it is lit and the frames arrow on the downlink
// while it is lit, so the loop's direction is visible exactly when something
// is crossing. A region of kind `ghost` is drawn dashed and hollow: it marks
// where a gaming GPU would be, and nothing is there.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  device: "ON THE DEVICE",
  network: "THE NETWORK \u2014 CROSSED TWICE",
  cloud: "NVIDIA DATA CENTER \u2014 ONE RIG",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  display: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  decoder: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  ghost: { fill: "#0f1622", stroke: "#3a4658", text: "#5a6b82" },
  input: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  downlink: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  uplink: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  edge: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  encoder: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  gpu: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  facility: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  game: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  storage: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  display: "#2a3a55",
  decoder: "#1d4555",
  ghost: "#0f1622",
  input: "#2f3a4a",
  downlink: "#1d4a45",
  uplink: "#1d4a45",
  edge: "#24425e",
  encoder: "#3a3355",
  gpu: "#2e3370",
  facility: "#4a3d18",
  game: "#4a2a4a",
  storage: "#1f4a33",
};

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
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

export function LoopView({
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
      aria-label={`${anatomy.name}: the device, the two directions of the network and one rig in an NVIDIA data center`}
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
        const up = anatomy.regions.find((r) => r.kind === "uplink");
        const down = anatomy.regions.find((r) => r.kind === "downlink");
        const arrows = [];
        if (up && active?.has(up.id)) {
          const y = up.y + MARGIN + up.h * 0.78;
          const x0 = up.x + MARGIN + 2;
          const x1 = up.x + up.w + MARGIN - 2;
          arrows.push(
            <g key="up">
              <line x1={x0} y1={y} x2={x1 - 1} y2={y} stroke="var(--accent)" strokeWidth={0.25} strokeDasharray="0.8 0.8" />
              <path d={`M ${x1} ${y} l -1.4 -0.8 v 1.6 z`} fill="var(--accent)" />
            </g>,
          );
        }
        if (down && active?.has(down.id)) {
          const y = down.y + MARGIN + down.h * 0.6;
          const x0 = down.x + MARGIN + 2;
          const x1 = down.x + down.w + MARGIN - 2;
          arrows.push(
            <g key="down">
              <line x1={x0 + 1} y1={y} x2={x1} y2={y} stroke="var(--accent)" strokeWidth={0.9} />
              <path d={`M ${x0} ${y} l 2 -1.3 v 2.6 z`} fill="var(--accent)" />
              <text x={(x0 + x1) / 2} y={y + 3} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
                megabits of video
              </text>
            </g>,
          );
        }
        if (arrows.length === 0) return null;
        return (
          <g className="link-flow" pointerEvents="none">
            {arrows}
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the device: click out, photon back
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the rig: game, GPU, encoder
      </text>
    </svg>
  );
}
