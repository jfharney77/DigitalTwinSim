import type { StackAnatomy, StackRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field. The `active` set lights regions up during
// playback, and three paths are derived from it by region kind: a model
// call (agent to the inference route), an allowed tool call (agent to the
// tools), and a refused outbound request, which is drawn dashed in the
// error colour and stops at the edge of the desk.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;
const REFUSED = "#e0605a";

const ZONE_LABEL: Record<string, string> = {
  people: "THE WORKGROUP",
  workstation: "ON THE WORKSTATION",
  outside: "OUTSIDE",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  workgroup: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  queue: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  operator: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  agent: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  policy: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  tools: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  data: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  router: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  model: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  gpu: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  boundary: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  cloud: { fill: "#16181d", stroke: "#3a3f4a", text: "#737b8a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  workgroup: "#2a3a55",
  queue: "#4a3d18",
  operator: "#4a2a4a",
  agent: "#2e3370",
  policy: "#4a3018",
  tools: "#24425e",
  data: "#1f4a33",
  router: "#1d4555",
  model: "#3a2a4a",
  gpu: "#2f3a4a",
  boundary: "#4a2a24",
  cloud: "#2a2e38",
};

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone === "edge") continue;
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
      aria-label={`${anatomy.name}: the workgroup, the workstation behind its policy layer, the edge of the desk and a hosted model API outside it`}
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
        const by = (kind: RegionKind) => anatomy.regions.find((r) => r.kind === kind);
        const agent = by("agent");
        const policy = by("policy");
        const router = by("router");
        const tools = by("tools");
        const edge = by("boundary");
        if (!agent || !policy || !active?.has(agent.id) || !active?.has(policy.id)) {
          return null;
        }
        const x0 = agent.x + agent.w + MARGIN;
        const path = (toX: number, y: number, label: string, refused = false) => {
          const colour = refused ? REFUSED : "var(--accent)";
          return (
            <g className="link-flow" pointerEvents="none">
              <line
                x1={x0}
                y1={y}
                x2={toX - 1.4}
                y2={y}
                stroke={colour}
                strokeWidth={refused ? 0.35 : 0.45}
                strokeDasharray={refused ? "0.9 0.7" : undefined}
              />
              {refused ? (
                <path
                  d={`M ${toX - 2} ${y - 1} l 2 2 m 0 -2 l -2 2`}
                  stroke={colour}
                  strokeWidth={0.5}
                  fill="none"
                />
              ) : (
                <path d={`M ${toX} ${y} l -1.6 -0.9 v 1.8 z`} fill={colour} />
              )}
              <text
                x={policy.x + policy.w + MARGIN + 1}
                y={y - 0.7}
                fill={colour}
                fontSize={1.3}
                letterSpacing={0.15}
              >
                {label}
              </text>
            </g>
          );
        };
        if (edge && active.has(edge.id)) {
          // Between the tools row and the inference route: the request
          // crosses the policy band and stops at the edge of the desk.
          const y = (tools ? tools.y + tools.h : policy.y) + MARGIN + 1.5;
          return path(edge.x + MARGIN, y, "outbound request refused, nothing sent", true);
        }
        if (router && active.has(router.id)) {
          return path(router.x + MARGIN, router.y + router.h / 2 + MARGIN, "");
        }
        if (tools && active.has(tools.id)) {
          return path(tools.x + MARGIN, tools.y + tools.h / 2 + MARGIN, "");
        }
        return null;
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the workgroup: requests arrive here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — outside the desk: nothing is sent here
      </text>
    </svg>
  );
}
