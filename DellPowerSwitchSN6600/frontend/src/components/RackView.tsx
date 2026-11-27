import type { RackAnatomy, RackRegion, RegionKind } from "../types";

// Data-driven rack renderer: draws whatever regions the backend sends, so a
// taller rack is data (anatomy.py), not code. The coolant path is derived
// from region kinds: CDU to the supply manifold, a branch through every
// switch, the return manifold back to the CDU, and inside the opened switch
// the plate circuit out to the coupler pair. Cold is drawn blue, warm red,
// and both stay grey until the trace lights the manifolds.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  power: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  management: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  manifold: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  switch: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  cdu: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  facility: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  optics: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  asic: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  cpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  coldplate: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  coupling: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  power: "#4a3d18",
  management: "#3a3355",
  manifold: "#1d3a66",
  switch: "#2e3370",
  cdu: "#1d4555",
  facility: "#1d4a45",
  optics: "#24452e",
  asic: "#3a3355",
  cpu: "#4a3d18",
  coldplate: "#1d4555",
  coupling: "#4a2a24",
};

export function RackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: RackAnatomy;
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
  const rx = (r: RackRegion) => r.x + MARGIN;
  const ry = (r: RackRegion) => r.y + MARGIN;
  const mid = (r: RackRegion) => rx(r) + r.w / 2;

  const byX = (a: RackRegion, b: RackRegion) => a.x - b.x;
  const manifolds = anatomy.regions.filter((r) => r.kind === "manifold").sort(byX);
  const supply = manifolds[0];
  const ret = manifolds[manifolds.length - 1];
  const switches = anatomy.regions.filter((r) => r.kind === "switch");
  const cdu = anatomy.regions.find((r) => r.kind === "cdu");
  const facility = anatomy.regions.find((r) => r.kind === "facility");
  const plate = anatomy.regions.find((r) => r.kind === "coldplate");
  const coupling = anatomy.regions.find((r) => r.kind === "coupling");
  const power = anatomy.regions.find((r) => r.kind === "power");
  // Coolant is drawn moving once the trace lights the manifolds; the busbar
  // feeds are drawn live once the trace lights the busbar.
  const wet = manifolds.some((m) => active?.has(m.id));
  const live = !!power && (active?.has(power.id) ?? false);
  const COLD = wet ? "#4f7cff" : "#2b3950";
  const WARM = wet ? "#c97a6a" : "#2b3950";

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: RackRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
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

      {/* The coolant path, derived from region kinds. */}
      <g strokeWidth={0.5} fill="none" strokeLinecap="round">
        {supply &&
          ret &&
          switches.map((sw) => (
            <g key={`${sw.id}-branch`}>
              <line
                x1={rx(supply) + supply.w}
                y1={ry(sw) + sw.h / 2}
                x2={rx(sw)}
                y2={ry(sw) + sw.h / 2}
                stroke={COLD}
              />
              <line
                x1={rx(sw) + sw.w}
                y1={ry(sw) + sw.h / 2}
                x2={rx(ret)}
                y2={ry(sw) + sw.h / 2}
                stroke={WARM}
              />
            </g>
          ))}
        {cdu && supply && (
          <line
            x1={mid(supply)}
            y1={ry(supply) + supply.h}
            x2={mid(supply)}
            y2={ry(cdu)}
            stroke={COLD}
          />
        )}
        {facility && ret && (
          <line
            x1={mid(ret)}
            y1={ry(ret) + ret.h}
            x2={mid(ret)}
            y2={ry(facility)}
            stroke={WARM}
          />
        )}
        {cdu && facility && (
          <line
            x1={rx(cdu) + cdu.w}
            y1={ry(cdu) + cdu.h / 2}
            x2={rx(facility)}
            y2={ry(facility) + facility.h / 2}
            stroke={WARM}
          />
        )}
        {plate && coupling && (
          <line
            x1={rx(plate) + plate.w}
            y1={ry(plate) + plate.h / 2}
            x2={rx(coupling)}
            y2={ry(plate) + plate.h / 2}
            stroke={WARM}
          />
        )}
      </g>
      {/* Busbar drops: one feed per switch, drawn dashed down the left of
          the switch stack and solid once the bar is live. */}
      {power && switches.length > 0 && (
        <line
          x1={rx(switches[0]) + 1.2}
          y1={ry(power) + power.h}
          x2={rx(switches[0]) + 1.2}
          y2={ry(switches[switches.length - 1])}
          stroke={live ? "#c9a94f" : "#3a3320"}
          strokeWidth={0.35}
          strokeDasharray={live ? undefined : "0.8 0.8"}
        />
      )}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        RACK ↑ — cold in on the left, warm out on the right, no fans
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
