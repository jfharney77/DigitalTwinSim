import type { DeskAnatomy, DeskRegion, RegionKind } from "../types";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the workstation is data (anatomy.py), not code — same principle as the
// other twins' map views. The `active` set lights regions during playback,
// and `loads` draws the GPU's path into LPDDR5X across NVLink-C2C, derived
// from region kinds, whenever the trace says the GPU is reading there.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  addressspace: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  cpumemory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  gpumemory: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  cpu: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  c2c: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  gpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  pcie: { fill: "#1a2230", stroke: "#3a4a5e", text: "#8fa3bd" },
  storage: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  display: { fill: "#1f2630", stroke: "#4a5a6e", text: "#9fb0c4" },
  network: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  addressspace: "#2e3370",
  cpumemory: "#3a2a4a",
  gpumemory: "#4a3d18",
  cpu: "#3a3355",
  c2c: "#1d4555",
  gpu: "#4a3d18",
  pcie: "#2a3648",
  storage: "#24452e",
  display: "#2e3a48",
  network: "#24452e",
  cooling: "#1d4a45",
  power: "#4a2a24",
};

function centre(r: DeskRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function DeskView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  loads,
}: {
  anatomy: DeskAnatomy;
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
  // True while the GPU is reading LPDDR5X-resident weights over NVLink-C2C.
  loads?: boolean;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: DeskRegion) => r.x + MARGIN;
  const ry = (r: DeskRegion) => r.y + MARGIN;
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
      {loads && loadPath(anatomy)}
      {/* Orientation: the abstraction on top, the peripherals at the bottom. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        TOP — one coherent address space
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BELOW — PCIe peripherals, never between the chips
      </text>
    </svg>
  );
}

// The GPU's loads into LPDDR5X: from the CPU-side memory, down through the
// C2C link, into the GPU. Derived from region kinds, so a redrawn map keeps
// the path. Dashed on purpose: these are reads, not a copy.
function loadPath(anatomy: DeskAnatomy) {
  const find = (k: RegionKind) => anatomy.regions.find((r) => r.kind === k);
  const mem = find("cpumemory");
  const link = find("c2c");
  const gpu = find("gpu");
  if (!mem || !link || !gpu) return null;
  const a = centre(mem);
  const b = centre(link);
  const c = centre(gpu);
  return (
    <path
      className="load-path"
      d={`M ${a.x} ${a.y} L ${b.x} ${a.y} L ${b.x} ${b.y} L ${c.x} ${c.y}`}
      fill="none"
      stroke="var(--accent)"
      strokeWidth={0.6}
      strokeDasharray="1.4 1"
      pointerEvents="none"
    />
  );
}
