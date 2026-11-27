import type { RobotAnatomy, BoardRegion, RegionKind } from "../types";

// Data-driven robot-and-module renderer: draws whatever regions the backend
// sends, so the layout is data (anatomy.py), not code. Zone outlines are
// derived from each region's `tile` field, and so is the robot boundary: a
// dashed line in the gap between the last on-robot region and the first
// off-robot one. The `active` set lights regions up during loop playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const TILE_LABEL: Record<string, string> = {
  robot: "ROBOT BODY",
  carrier: "CARRIER BOARD",
  module: "JETSON T5000 MODULE",
  radio: "RADIO",
  offboard: "OFF THE ROBOT",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  sensor: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  actuator: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  power: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  sensorlink: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  fieldbus: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  storage: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  gpu: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  vision: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  cpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  radio: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  network: { fill: "#231d1d", stroke: "#5a4444", text: "#a08080" },
  offboard: { fill: "#1d1d23", stroke: "#44445a", text: "#8a8aa6" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  sensor: "#1d4555",
  actuator: "#4a3018",
  power: "#1f4a33",
  sensorlink: "#24425e",
  fieldbus: "#3a3355",
  storage: "#2f3a4a",
  cooling: "#1d4a45",
  gpu: "#24452e",
  vision: "#2e3370",
  cpu: "#4a3d18",
  memory: "#3a2a4a",
  radio: "#4a2a24",
  network: "#3d2c2c",
  offboard: "#2e2e3d",
};

// The x position of the robot boundary: midway across the gap between the
// rightmost on-robot region and the leftmost off-robot one. Null if the
// anatomy draws nothing off the robot.
function robotBoundary(regions: BoardRegion[]): number | null {
  const on = regions.filter((r) => r.tile !== "offboard");
  const off = regions.filter((r) => r.tile === "offboard");
  if (on.length === 0 || off.length === 0) return null;
  const edge = Math.max(...on.map((r) => r.x + r.w));
  const world = Math.min(...off.map((r) => r.x));
  return (edge + world) / 2;
}

function tileBoxes(regions: BoardRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    const b = boxes.get(r.tile);
    boxes.set(
      r.tile,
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

export function BoardView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: RobotAnatomy;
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
  const rx = (r: BoardRegion) => r.x + MARGIN;
  const ry = (r: BoardRegion) => r.y + MARGIN;
  const boundary = robotBoundary(anatomy.regions);
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name}: map of the robot, the module and what is off the robot`}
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
            {TILE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
      {boundary !== null && (
        <g className="robot-boundary">
          <line
            x1={boundary + MARGIN}
            y1={1.5}
            x2={boundary + MARGIN}
            y2={H - 1.5}
            stroke="#7d8da3"
            strokeWidth={0.3}
            strokeDasharray="1.2 0.9"
          />
          <text
            x={boundary + MARGIN}
            y={H - 12}
            textAnchor="middle"
            fill="#7d8da3"
            fontSize={1.2}
            letterSpacing={0.2}
            transform={`rotate(-90 ${boundary + MARGIN} ${H - 12})`}
          >
            EDGE OF THE ROBOT
          </text>
        </g>
      )}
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
        LEFT — the robot: body, carrier board, module, radio
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — off the robot, past the gap
      </text>
    </svg>
  );
}
