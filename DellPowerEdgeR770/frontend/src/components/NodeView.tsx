import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";

// Data-driven server floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.
// The host processor module's outline is derived from the region kinds: the
// bar is the bounding box of the processors and memory, the stem is the
// `hpm` region, so the T is data too.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  cpu: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  memory: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  hpm: { fill: "#1a2233", stroke: "#3a4a6b", text: "#7a90c0" },
  connector: { fill: "#33301a", stroke: "#7a7030", text: "#d6c860" },
  scm: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  network: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  boot: { fill: "#2a1f2e", stroke: "#5a4066", text: "#b07ac0" },
  riser: { fill: "#1f2a2e", stroke: "#3f5a66", text: "#7aa5b5" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  storage: "#3a2a4a",
  cooling: "#1d4a45",
  cpu: "#4a3318",
  memory: "#3a3355",
  hpm: "#283655",
  connector: "#575020",
  scm: "#1d4555",
  network: "#24452e",
  boot: "#45304a",
  riser: "#2f454d",
  power: "#4a2a24",
};

// The kinds that are physically part of the host processor module.
const HPM_KINDS: RegionKind[] = ["cpu", "memory", "hpm"];
const HPM_PAD = 0.9;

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
  // The HPM outline: one box around the processors and memory (the bar of
  // the T) and one around each `hpm` region (the stem).
  const bar = anatomy.regions.filter((r) => r.kind === "cpu" || r.kind === "memory");
  const stems = anatomy.regions.filter((r) => r.kind === "hpm");
  const barBox =
    bar.length > 0
      ? {
          x0: Math.min(...bar.map((r) => r.x)),
          y0: Math.min(...bar.map((r) => r.y)),
          x1: Math.max(...bar.map((r) => r.x + r.w)),
          y1: Math.max(...bar.map((r) => r.y + r.h)),
        }
      : null;
  const hpmLit = anatomy.regions.some(
    (r) => HPM_KINDS.includes(r.kind) && (active?.has(r.id) ?? false),
  );
  const hpmLook = stems[0] ? regionLook?.(stems[0].id) : undefined;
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
      {/* The host processor module, outlined under its parts: the bar of
          the T around the processors and memory, joined to the stem. */}
      <g
        className="hpm-outline"
        pointerEvents="none"
        style={hpmLook ? { opacity: hpmLook.opacity } : undefined}
      >
        {barBox && (
          <rect
            x={barBox.x0 + MARGIN - HPM_PAD}
            y={barBox.y0 + MARGIN - HPM_PAD}
            width={barBox.x1 - barBox.x0 + 2 * HPM_PAD}
            height={barBox.y1 - barBox.y0 + 2 * HPM_PAD}
            rx={1}
            fill="#101a2a"
            stroke={hpmLit ? "var(--accent)" : "#3a4a6b"}
            strokeOpacity={hpmLit ? 0.7 : 0.8}
            strokeWidth={0.22}
            strokeDasharray={hpmLit ? undefined : "1 0.7"}
          />
        )}
        {barBox &&
          stems.map((s) => (
            <rect
              key={s.id}
              x={barBox.x1 + MARGIN + HPM_PAD}
              y={s.y + MARGIN}
              width={Math.max(s.x - barBox.x1 - HPM_PAD, 0)}
              height={s.h}
              fill="#101a2a"
              stroke="none"
            />
          ))}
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
      {/* Orientation: top-down into the chassis, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FRONT — drive bay &amp; fans
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — cards between two power supplies
      </text>
    </svg>
  );
}
