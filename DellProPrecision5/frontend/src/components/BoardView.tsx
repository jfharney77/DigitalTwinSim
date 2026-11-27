import type { LaptopAnatomy, BoardRegion, RegionKind } from "../types";

// Data-driven service-view renderer: draws whatever regions the backend
// sends, so the laptop is data (anatomy.py), not code — same principle as the
// other twins' map views. The `active` set lights regions during playback.
// The mainboard outline is derived from each region's `attach` field (the
// soldered parts and the module mounted among them), and `memoryOut` draws
// the module's slot empty while the trace has no module installed.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  cpu: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  connector: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  memory: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  gpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  gpumemory: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  storage: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  battery: { fill: "#1f2630", stroke: "#4a5a6e", text: "#9fb0c4" },
  cover: { fill: "#1a2230", stroke: "#3a4a5e", text: "#8fa3bd" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  cpu: "#3a3355",
  connector: "#1d4555",
  memory: "#2e3370",
  gpu: "#4a3d18",
  gpumemory: "#4a3d18",
  storage: "#24452e",
  power: "#4a2a24",
  cooling: "#1d4a45",
  battery: "#2e3a48",
  cover: "#2a3648",
};

// The mainboard, derived from the data: the bounding box of every soldered
// part, which by construction (and by test) contains the module too.
function boardOutline(anatomy: LaptopAnatomy) {
  const on = anatomy.regions.filter((r) => r.attach === "soldered");
  if (on.length === 0) return null;
  const x0 = Math.min(...on.map((r) => r.x));
  const y0 = Math.min(...on.map((r) => r.y));
  const x1 = Math.max(...on.map((r) => r.x + r.w));
  const y1 = Math.max(...on.map((r) => r.y + r.h));
  const pad = 1.6;
  return { x: x0 - pad, y: y0 - pad, w: x1 - x0 + 2 * pad, h: y1 - y0 + 2 * pad };
}

export function BoardView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  memoryOut,
}: {
  anatomy: LaptopAnatomy;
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
  // True while the trace has no module installed: the slot is drawn empty.
  memoryOut?: boolean;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: BoardRegion) => r.x + MARGIN;
  const ry = (r: BoardRegion) => r.y + MARGIN;
  const board = boardOutline(anatomy);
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
      aria-label={`${anatomy.name} service view`}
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
      {board && (
        <g pointerEvents="none">
          <rect
            x={board.x + MARGIN}
            y={board.y + MARGIN}
            width={board.w}
            height={board.h}
            rx={1}
            fill="#101c16"
            stroke="#2c4a38"
            strokeWidth={0.3}
          />
          <text
            x={board.x + MARGIN + 0.8}
            y={board.y + board.h + MARGIN - 0.7}
            fill="#4d7a5f"
            fontSize={1.4}
            letterSpacing={0.3}
          >
            MAINBOARD
          </text>
        </g>
      )}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const empty = !!memoryOut && r.kind === "memory";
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
              fill={empty ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={empty ? "1.2 0.8" : undefined}
            />
            {empty && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + 2.4}
                textAnchor="middle"
                fill="var(--accent)"
                fontSize={1.15}
                letterSpacing={0.1}
              >
                slot empty — module out
              </text>
            )}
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
      {/* Orientation: what stays, and what unscrews. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        MAINBOARD — soldered parts leave only with the board
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        LPCAMM2 — the memory unscrews
      </text>
    </svg>
  );
}
