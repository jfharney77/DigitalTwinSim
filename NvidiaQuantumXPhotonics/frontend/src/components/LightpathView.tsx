import type { SwitchAnatomy, SwitchRegion, RegionKind } from "../types";

// Data-driven renderer: draws whatever regions the backend sends, so the map
// is data (anatomy.py), not code. The links are derived from region kinds:
// short copper stubs from the ASIC to each optical sub-assembly, data fibre
// from the sub-assemblies to the connectors and on to the far end, laser
// fibre from the laser sources back to the sub-assemblies, and — dashed, and
// only when the trace lights them — the board trace and cages a pluggable
// switch would have.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  asic: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  engine: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  fiber: { fill: "#161c2a", stroke: "#2b3950", text: "#6b7c94" },
  ghost: { fill: "#0d1420", stroke: "#4a5a72", text: "#6b7c94" },
  faceplate: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  laser: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  farend: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  package: { fill: "#1a1a26", stroke: "#3a3a52", text: "#7a7a9a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  cooling: "#1d4a45",
  power: "#4a2a24",
  asic: "#3a3355",
  engine: "#2e3370",
  fiber: "#1f2a40",
  ghost: "#2a2233",
  faceplate: "#24452e",
  laser: "#4a3d18",
  farend: "#1d3a66",
  package: "#2a2a40",
};

export function LightpathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: SwitchAnatomy;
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
  const rx = (r: SwitchRegion) => r.x + MARGIN;
  const ry = (r: SwitchRegion) => r.y + MARGIN;
  const mid = (r: SwitchRegion) => rx(r) + r.w / 2;

  const byKind = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const asic = byKind("asic")[0];
  const engines = byKind("engine");
  const fibers = byKind("fiber");
  const faceplate = byKind("faceplate")[0];
  const laser = byKind("laser")[0];
  const farEnd = byKind("farend")[0];
  // The data fibre is the one level with the connectors; the laser fibre is
  // the one level with the laser sources.
  const overlapsY = (a: SwitchRegion, b?: SwitchRegion) =>
    !!b && a.y < b.y + b.h && b.y < a.y + a.h;
  const dataFiber = fibers.find((f) => overlapsY(f, faceplate));
  const laserFiber = fibers.find((f) => overlapsY(f, laser));
  const lit = (r?: SwitchRegion) => !!r && (active?.has(r.id) ?? false);
  const midY = (r: SwitchRegion) => ry(r) + r.h / 2;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: SwitchRegion) => {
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
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // What is never built is always drawn dashed.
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
      aria-label={`${anatomy.name} light-path map`}
      role="img"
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

      {/* Copper: the ASIC to each optical sub-assembly. Millimetres. */}
      {asic && (
        <g stroke={lit(asic) ? "#8f7fff" : "#4a4066"} strokeWidth={0.5}>
          {engines.map((e) => {
            const above = e.y < asic.y;
            return (
              <line
                key={`cu-${e.id}`}
                x1={mid(e)}
                y1={above ? ry(e) + e.h : ry(e)}
                x2={mid(e)}
                y2={above ? ry(asic) : ry(asic) + asic.h}
              />
            );
          })}
        </g>
      )}
      {/* Data fibre: sub-assemblies to the fibre run, the run to the
          connectors, the connectors to the far end. */}
      {dataFiber && (
        <g
          stroke={lit(dataFiber) ? "#6ab585" : "#2b3950"}
          strokeWidth={0.22}
          fill="none"
        >
          {engines.map((e) => (
            <polyline
              key={`df-${e.id}`}
              points={`${rx(e) + e.w},${midY(e)} ${rx(dataFiber) - 2.5},${midY(e)} ${
                rx(dataFiber) - 2.5
              },${midY(dataFiber)} ${rx(dataFiber)},${midY(dataFiber)}`}
            />
          ))}
          {faceplate && (
            <line
              x1={rx(dataFiber) + dataFiber.w}
              y1={midY(dataFiber)}
              x2={rx(faceplate)}
              y2={midY(dataFiber)}
            />
          )}
          {faceplate && farEnd && (
            <line
              x1={rx(faceplate) + faceplate.w}
              y1={midY(faceplate)}
              x2={rx(farEnd)}
              y2={midY(faceplate)}
            />
          )}
        </g>
      )}
      {/* Laser fibre: the laser sources back to the sub-assemblies. */}
      {laserFiber && laser && (
        <g
          stroke={lit(laserFiber) ? "#c9a94f" : "#3a3320"}
          strokeWidth={0.22}
          strokeDasharray="0.5 0.5"
          fill="none"
        >
          <line
            x1={rx(laser)}
            y1={midY(laserFiber)}
            x2={rx(laserFiber) + laserFiber.w}
            y2={midY(laserFiber)}
          />
          {engines.map((e) => (
            <polyline
              key={`lf-${e.id}`}
              points={`${rx(laserFiber)},${midY(laserFiber)} ${rx(laserFiber) - 4},${midY(
                laserFiber,
              )} ${rx(laserFiber) - 4},${midY(e) + 1.2} ${rx(e) + e.w},${midY(e) + 1.2}`}
            />
          ))}
        </g>
      )}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ASIC PACKAGE ← bits become light here
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FACEPLATE → fibre out, laser light in
      </text>
    </svg>
  );
}
