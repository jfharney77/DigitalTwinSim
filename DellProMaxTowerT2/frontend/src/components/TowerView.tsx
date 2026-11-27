import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";

// Data-driven power-map renderer: draws whatever regions the backend sends,
// so the tower is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback, and
// `load` draws the budget inside the supply: a bar whose filled share is the
// DC load over the rating, so headroom is the part of the supply left dark.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  wall: { fill: "#1f2630", stroke: "#4a5a6e", text: "#9fb0c4" },
  supply: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  rail: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  cpu: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  gpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  slot: { fill: "#1a2230", stroke: "#3a4a5e", text: "#8fa3bd" },
  aux: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  storage: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  board: { fill: "#1a2230", stroke: "#3a4a5e", text: "#8fa3bd" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  wall: "#2e3a48",
  supply: "#4a2a24",
  rail: "#2e3370",
  cpu: "#3a3355",
  gpu: "#4a3d18",
  slot: "#2a3648",
  aux: "#1d4555",
  memory: "#3a2a4a",
  storage: "#24452e",
  board: "#2a3648",
  cooling: "#1d4a45",
};

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  load,
}: {
  anatomy: TowerAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // DC load over the supply's rating, 0..1. Drawn as a bar inside the supply.
  load?: number;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: TowerRegion) => r.x + MARGIN;
  const ry = (r: TowerRegion) => r.y + MARGIN;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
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
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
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
      {load !== undefined && budgetBar(anatomy, load)}
      {/* Orientation: consumers on top, the supply they stand on below. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ABOVE — the parts that draw power
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BELOW — the one supply they all share
      </text>
    </svg>
  );
}

// The budget, drawn where it lives: a track along the bottom of the supply
// whose filled share is the DC load over the rating. Derived from the region
// kind, so a redrawn map keeps the bar.
function budgetBar(anatomy: TowerAnatomy, load: number) {
  const psu = anatomy.regions.find((r) => r.kind === "supply");
  if (!psu) return null;
  const x = psu.x + MARGIN + 1.2;
  const w = psu.w - 2.4;
  const y = psu.y + MARGIN + psu.h - 2.4;
  const share = Math.max(0, Math.min(1, load));
  return (
    <g className="budget-bar" pointerEvents="none">
      <rect x={x} y={y} width={w} height={1.2} rx={0.4} fill="#160d0d" stroke="#6b3a3a" strokeWidth={0.15} />
      <rect x={x} y={y} width={w * share} height={1.2} rx={0.4} fill="var(--accent)" />
    </g>
  );
}
