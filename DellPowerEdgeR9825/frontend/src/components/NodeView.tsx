import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different row or server is data (anatomy.py), not code. The `active` set
// lights regions up during playback. Two faint outlines are derived from the
// region kinds: the rack column around the old servers, and the chassis
// around the opened-up R9825.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  legacy: { fill: "#1f2430", stroke: "#465066", text: "#8f9bb3" },
  network: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  footprint: { fill: "#33301a", stroke: "#7a7030", text: "#d6c860" },
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  cpu: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  memory: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  pcie: { fill: "#1f2a2e", stroke: "#3f5a66", text: "#7aa5b5" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  legacy: "#343d52",
  network: "#24452e",
  footprint: "#575020",
  storage: "#3a2a4a",
  cooling: "#1d4a45",
  cpu: "#4a3318",
  memory: "#3a3355",
  pcie: "#2f454d",
  management: "#1d4555",
  power: "#4a2a24",
};

// The kinds that draw the opened-up server; everything else is the old row,
// the network between, or the to-scale footprint.
const SERVER_KINDS: RegionKind[] = [
  "storage", "cooling", "cpu", "memory", "pcie", "management", "power",
];
const OUTLINE_PAD = 1.2;

function boundsOf(rs: NodeRegion[]) {
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: NodeAnatomy;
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
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  const rackBox = boundsOf(anatomy.regions.filter((r) => r.kind === "legacy"));
  const serverBox = boundsOf(
    anatomy.regions.filter((r) => SERVER_KINDS.includes(r.kind)),
  );
  const outlines = [
    {
      key: "rack",
      box: rackBox,
      label: `OLD ROW · ${anatomy.regions.filter((r) => r.kind === "legacy").length} × 2U`,
    },
    { key: "server", box: serverBox, label: "R9825 · OPENED, FRONT AT LEFT" },
  ];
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
      role="img"
      aria-label={`${anatomy.name} map`}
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
      {/* The rack column and the server chassis, outlined under their
          parts and labelled above. */}
      <g className="group-outline" pointerEvents="none">
        {outlines.map(
          (o) =>
            o.box && (
              <g key={o.key}>
                <rect
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  y={o.box.y0 + MARGIN - OUTLINE_PAD}
                  width={o.box.x1 - o.box.x0 + 2 * OUTLINE_PAD}
                  height={o.box.y1 - o.box.y0 + 2 * OUTLINE_PAD}
                  rx={1}
                  fill="#101a2a"
                  stroke="#3a4a6b"
                  strokeOpacity={0.8}
                  strokeWidth={0.22}
                  strokeDasharray="1 0.7"
                />
                <text
                  x={o.box.x0 + MARGIN - OUTLINE_PAD}
                  y={o.box.y0 + MARGIN - OUTLINE_PAD - 1}
                  fill="#5a6b82"
                  fontSize={1.6}
                  letterSpacing={0.3}
                >
                  {o.label}
                </text>
              </g>
            ),
        )}
      </g>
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
      {/* Orientation: the two sides, and the scale note. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        BEFORE — thirteen servers, 26U
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        AFTER — one server, 3U (small box is to the old row&apos;s scale)
      </text>
    </svg>
  );
}
