import type { SledAnatomy, SledRegion, RegionKind } from "../types";

// Data-driven sled floorplan renderer: draws whatever regions the backend
// sends, so a different sled is data (anatomy.py), not code. The `active`
// set lights regions up during bring-up playback. The processor package's
// outline is derived from the region kinds: it is the bounding box of the
// cores and the accelerator, so "the accelerator is inside the processor" is
// drawn from the data, not asserted by the renderer.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  timing: { fill: "#33301a", stroke: "#7a7030", text: "#d6c860" },
  nic: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  ports: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  mgmt: { fill: "#1a2233", stroke: "#3a4a6b", text: "#7a90c0" },
  cores: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  accelerator: { fill: "#2a1f2e", stroke: "#5a4066", text: "#b07ac0" },
  memory: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  timing: "#575020",
  nic: "#24452e",
  ports: "#1d4555",
  mgmt: "#283655",
  cores: "#4a3318",
  accelerator: "#45304a",
  memory: "#3a3355",
  storage: "#3a2a4a",
  cooling: "#1d4a45",
  power: "#4a2a24",
};

// The kinds that make up the processor package.
const SOC_KINDS: RegionKind[] = ["cores", "accelerator"];
const SOC_PAD = 1.2;

export function SledView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: SledAnatomy;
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
  const rx = (r: SledRegion) => r.x + MARGIN;
  const ry = (r: SledRegion) => r.y + MARGIN;
  // The processor package: one box around the cores and the accelerator.
  const soc = anatomy.regions.filter((r) => SOC_KINDS.includes(r.kind));
  const socBox =
    soc.length > 0
      ? {
          x0: Math.min(...soc.map((r) => r.x)),
          y0: Math.min(...soc.map((r) => r.y)),
          x1: Math.max(...soc.map((r) => r.x + r.w)),
          y1: Math.max(...soc.map((r) => r.y + r.h)),
        }
      : null;
  const socLit = soc.some((r) => active?.has(r.id) ?? false);
  const socLook = soc[0] ? regionLook?.(soc[0].id) : undefined;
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
      aria-label={`${anatomy.name} floorplan`}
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
      {/* The processor package, outlined under its parts: the cores and,
          inside the same outline, the accelerator. */}
      <g
        className="soc-outline"
        pointerEvents="none"
        style={socLook ? { opacity: socLook.opacity } : undefined}
      >
        {socBox && (
          <>
            <rect
              x={socBox.x0 + MARGIN - SOC_PAD}
              y={socBox.y0 + MARGIN - SOC_PAD}
              width={socBox.x1 - socBox.x0 + 2 * SOC_PAD}
              height={socBox.y1 - socBox.y0 + 2 * SOC_PAD}
              rx={1}
              fill="#101a2a"
              stroke={socLit ? "var(--accent)" : "#6b4a2b"}
              strokeOpacity={socLit ? 0.7 : 0.8}
              strokeWidth={0.22}
              strokeDasharray={socLit ? undefined : "1 0.7"}
            />
            <text
              x={socBox.x1 + MARGIN}
              y={socBox.y1 + MARGIN - 1.2}
              textAnchor="end"
              fill="#6b4a2b"
              fontSize={1.05}
              letterSpacing={0.1}
            >
              ONE PACKAGE
            </text>
          </>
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
      {/* Orientation: top-down into the sled, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FRONT — every port and the timing connectors
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — fans and DC from the chassis
      </text>
    </svg>
  );
}
