import type { FabricAnatomy, FabricRegion, RegionKind } from "../types";

// Data-driven rack renderer: draws whatever regions the backend sends, so a
// different rack is data (anatomy.py), not code. The cables are derived from
// region kinds: every bond runs one cable to EACH leaf, and every leaf runs
// uplinks to every spine. When the trace says which leaves are forwarding,
// a cable to a leaf that is not forwarding is drawn dashed and dim.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  spine: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  uplink: { fill: "#161c2a", stroke: "#2b3950", text: "#6b7c94" },
  leaf: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  interconnect: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  backup: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  logical: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  bond: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  server: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  spine: "#2e3370",
  uplink: "#1f2a40",
  leaf: "#1d3a66",
  interconnect: "#3a3355",
  backup: "#1d4555",
  logical: "#1d4a45",
  bond: "#24452e",
  server: "#4a3d18",
};

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  forwarding,
  camera,
  regionLook,
}: {
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Leaf ids whose server-facing ports are forwarding at this trace step.
  // Undefined (the anatomy and catalog pages) draws every cable neutral.
  forwarding?: Set<string>;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: FabricRegion) => r.x + MARGIN;
  const ry = (r: FabricRegion) => r.y + MARGIN;
  const mid = (r: FabricRegion) => rx(r) + r.w / 2;

  const spines = anatomy.regions.filter((r) => r.kind === "spine");
  const leaves = anatomy.regions.filter((r) => r.kind === "leaf");
  const bonds = anatomy.regions.filter((r) => r.kind === "bond");
  const servers = anatomy.regions.filter((r) => r.kind === "server");

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // A cable's look: neutral with no trace, bright when its leaf forwards,
  // dashed and dim when the leaf is away or holding its ports down.
  const cable = (leafId: string) => {
    if (!forwarding) return { stroke: "#2b3950", dash: undefined, width: 0.22 };
    return forwarding.has(leafId)
      ? { stroke: "#6ab585", dash: undefined, width: 0.3 }
      : { stroke: "#4a3a3a", dash: "0.9 0.9", width: 0.2 };
  };

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.95;
    const fontSize = hSize;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    return (
      <g
        key={r.id}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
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
          // The bands sit over the cables, translucent, so the cables show
          // through them and the labels stay readable.
          fillOpacity={r.kind === "uplink" || r.kind === "logical" ? 0.82 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The logical switch is not hardware: always drawn dashed.
          strokeDasharray={r.kind === "logical" ? "1.2 0.9" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.h < 9 ? r.h / 2 + fontSize * 0.35 : 2.8)}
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
  };

  return (
    <svg
      viewBox={viewBox}
      aria-label={`${anatomy.name} rack map`}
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

      {/* Uplinks: every leaf to every spine, each leaf on its own links. */}
      <g fill="none">
        {leaves.map((l) => {
          const c = cable(l.id);
          return spines.map((s) => (
            <line
              key={`${l.id}-${s.id}`}
              x1={mid(l)}
              y1={ry(l)}
              x2={mid(s)}
              y2={ry(s) + s.h}
              stroke={forwarding?.has(l.id) ? "#5a4fc9" : c.stroke}
              strokeWidth={c.width}
              strokeDasharray={c.dash}
            />
          ));
        })}
        {/* The lesson: each bond runs one cable to EACH leaf. */}
        {bonds.map((b, i) =>
          leaves.map((l) => {
            const c = cable(l.id);
            const landing = rx(l) + (l.w * (i + 1)) / (bonds.length + 1);
            return (
              <line
                key={`${b.id}-${l.id}`}
                x1={mid(b)}
                y1={ry(b)}
                x2={landing}
                y2={ry(l) + l.h}
                stroke={c.stroke}
                strokeWidth={c.width}
                strokeDasharray={c.dash}
              />
            );
          }),
        )}
        {/* Each bond down to its server. */}
        {bonds.map((b, i) => {
          const s = servers[i];
          return s ? (
            <line
              key={`${b.id}-${s.id}`}
              x1={mid(b)}
              y1={ry(b) + b.h}
              x2={mid(s)}
              y2={ry(s)}
              stroke="#3a6647"
              strokeWidth={0.5}
            />
          ) : null;
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ROUTED ABOVE THE LEAVES ↑
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE LACP PARTNER BELOW THEM ↓
      </text>
    </svg>
  );
}
