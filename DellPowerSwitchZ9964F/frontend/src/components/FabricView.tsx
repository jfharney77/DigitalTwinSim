import type { FabricAnatomy, FabricRegion, RegionKind } from "../types";

// Data-driven fabric renderer: draws whatever regions the backend sends, so a
// bigger fabric is data (anatomy.py), not code — the same principle as the
// SN6000 twin's FabricView. The leaf/spine mesh, the leaf-to-pod drops and
// the ghost tier's would-be uplinks are all derived from region kinds.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  ghost: { fill: "#0d1420", stroke: "#4a5a72", text: "#6b7c94" },
  spine: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  manager: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  optics: { fill: "#161c2a", stroke: "#2b3950", text: "#6b7c94" },
  leaf: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  endpoint: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  chassis: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  asic: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  ports: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  nos: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  ghost: "#2a2233",
  spine: "#2e3370",
  manager: "#1d4555",
  optics: "#1f2a40",
  leaf: "#1d3a66",
  endpoint: "#4a3d18",
  chassis: "#1d4a45",
  asic: "#3a3355",
  ports: "#24452e",
  nos: "#4a2a24",
};

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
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
  const pods = anatomy.regions.filter((r) => r.kind === "endpoint");
  const ghosts = anatomy.regions.filter((r) => r.kind === "ghost");
  const ghostLit = ghosts.some((g) => active?.has(g.id));
  const meshLit = leaves.some((l) => active?.has(l.id));

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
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
          // The link band sits over the mesh, translucent, so the links show
          // through it and its label stays readable.
          fillOpacity={r.kind === "optics" ? 0.8 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The tier that is never built is always drawn dashed.
          strokeDasharray={isGhost ? "1.2 0.9" : undefined}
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
            y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
      aria-label={`${anatomy.name} fabric map`}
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

      {/* Leaf-to-spine mesh: every leaf reaches every spine. */}
      <g stroke={meshLit ? "#3d5a9e" : "#2b3950"} strokeWidth={0.22} fill="none">
        {leaves.map((l) =>
          spines.map((s) => (
            <line
              key={`${l.id}-${s.id}`}
              x1={mid(l)}
              y1={ry(l)}
              x2={mid(s)}
              y2={ry(s) + s.h}
            />
          )),
        )}
        {/* Each leaf down to the pod it serves. */}
        {leaves.map((l, i) => {
          const p = pods[i];
          return p ? (
            <line
              key={`${l.id}-${p.id}`}
              x1={mid(l)}
              y1={ry(l) + l.h}
              x2={mid(p)}
              y2={ry(p)}
            />
          ) : null;
        })}
      </g>
      {/* The uplinks a third tier would need: dashed, and only when the
          counterfactual fabric in the trace needs that tier. */}
      {ghostLit &&
        ghosts.map((g) => (
          <g key={`${g.id}-up`} stroke="#6b7c94" strokeWidth={0.2} strokeDasharray="0.8 0.8">
            {spines.map((s) => (
              <line key={s.id} x1={mid(s)} y1={ry(s)} x2={mid(s)} y2={ry(g) + g.h} />
            ))}
          </g>
        ))}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FABRIC ↑ — any pod to any pod: leaf, spine, leaf
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE SWITCH, OPENED ↓
      </text>
    </svg>
  );
}
