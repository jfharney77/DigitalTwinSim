import type { KitAnatomy, KitRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. The zone outlines are derived
// from each region's `zone` field: one around the software regions, one
// around all the hardware (the carrier board), and one around the module
// inside it. The `active` set lights regions up during playback, and the
// dashed line is derived from it and from region kinds: whenever a
// power-mode row is lit, a line runs from that row across the gap to the
// module, because a row is a set of caps on the silicon and nothing else.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  software: "SOFTWARE",
  carrier: "CARRIER BOARD",
  module: "ORIN NANO 8GB MODULE",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  os: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  mode: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  governor: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  cpu: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  gpu: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  regulator: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  storage: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  io: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  os: "#1d4555",
  mode: "#4a3d18",
  governor: "#4a2a4a",
  cpu: "#2e3370",
  gpu: "#1f4a33",
  memory: "#3a2a4a",
  regulator: "#4a2a24",
  storage: "#2f3a4a",
  cooling: "#1d4a45",
  power: "#4a3018",
  io: "#24425e",
};

type Box = { x0: number; y0: number; x1: number; y1: number };

function boxOf(regions: KitRegion[]): Box | null {
  if (regions.length === 0) return null;
  return {
    x0: Math.min(...regions.map((r) => r.x)),
    y0: Math.min(...regions.map((r) => r.y)),
    x1: Math.max(...regions.map((r) => r.x + r.w)),
    y1: Math.max(...regions.map((r) => r.y + r.h)),
  };
}

// Outlines, outermost first: software, then the carrier (which holds every
// hardware region), then the module inside it.
function tileBoxes(regions: KitRegion[]): [string, Box, number][] {
  const out: [string, Box, number][] = [];
  const software = boxOf(regions.filter((r) => r.zone === "software"));
  const carrier = boxOf(regions.filter((r) => r.zone !== "software"));
  const module = boxOf(regions.filter((r) => r.zone === "module"));
  if (software) out.push(["software", software, TILE_PAD]);
  if (carrier) out.push(["carrier", carrier, TILE_PAD]);
  if (module) out.push(["module", module, TILE_PAD * 0.55]);
  return out;
}

export function KitView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: KitAnatomy;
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
  const rx = (r: KitRegion) => r.x + MARGIN;
  const ry = (r: KitRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name}: the power-mode table and nvpmodel on the software side, and the carrier board and module on the hardware side`}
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
      {tileBoxes(anatomy.regions).map(([tile, b, pad]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - pad}
            y={b.y0 + MARGIN - pad}
            width={b.x1 - b.x0 + 2 * pad}
            height={b.y1 - b.y0 + 2 * pad}
            rx={1.2}
            fill={tile === "module" ? "#152033" : "#111a28"}
            stroke={tile === "module" ? "#4a5f7e" : "#34465e"}
            strokeWidth={0.3}
            strokeDasharray={tile === "module" ? undefined : "1 0.6"}
          />
          {(
            <text
              x={b.x0 + MARGIN - pad + 0.6}
              y={b.y0 + MARGIN - pad - 0.4}
              fill="#5a6b82"
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {ZONE_LABEL[tile] ?? tile.toUpperCase()}
            </text>
          )}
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
        const row = anatomy.regions.find(
          (r) => r.kind === "mode" && (active?.has(r.id) ?? false),
        );
        const module = boxOf(anatomy.regions.filter((r) => r.zone === "module"));
        if (!row || !module) return null;
        const x1 = row.x + MARGIN + row.w;
        const y1 = row.y + MARGIN + row.h / 2;
        const x2 = module.x0 + MARGIN - TILE_PAD * 0.55;
        const y2 = Math.min(Math.max(y1, module.y0 + MARGIN + 2), module.y1 + MARGIN - 2);
        return (
          <g className="power-path" pointerEvents="none">
            <line
              x1={x1}
              y1={y1}
              x2={x2 - 1.5}
              y2={y2}
              stroke="var(--accent)"
              strokeWidth={0.45}
              strokeDasharray="0.9 0.7"
            />
            <path d={`M ${x2} ${y2} l -1.6 -1 v 2 z`} fill="var(--accent)" />
            <text
              x={(x1 + x2) / 2}
              y={Math.min(y1, y2) - 1.1}
              textAnchor="middle"
              fill="var(--accent)"
              fontSize={1.3}
              letterSpacing={0.15}
            >
              clock caps
            </text>
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        SOFTWARE — what the Super update changed
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        HARDWARE — what it did not
      </text>
    </svg>
  );
}
