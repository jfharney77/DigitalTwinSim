import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";

// Data-driven node floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.
// The baseboard wiring is drawn from `anatomy.links`: one line between the
// centres of each linked pair of regions. NVLink lines turn bright once
// `nvlinkLive`; the GPU-to-SuperNIC-to-port lines once `fabricLive`.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  gpu: { fill: "#1c2b14", stroke: "#4a6b2b", text: "#9fd068" },
  nvswitch: { fill: "#10233a", stroke: "#2e5580", text: "#5a9ad6" },
  supernic: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  fabricport: { fill: "#2b2614", stroke: "#6b5f2b", text: "#d6c068" },
  compute: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  slot: { fill: "#1d2128", stroke: "#465060", text: "#8a96a8" },
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  airflow: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  gpu: "#2f4a18",
  nvswitch: "#173a60",
  supernic: "#24452e",
  fabricport: "#4a4118",
  compute: "#3a3355",
  slot: "#303846",
  storage: "#3a2a4a",
  airflow: "#1d4a45",
  power: "#4a2a24",
  management: "#1d4555",
};

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  nvlinkLive,
  fabricLive,
}: {
  anatomy: NodeAnatomy;
  // True once the trace has joined the GPUs: the NVLink lines draw bright.
  nvlinkLive?: boolean;
  // True once the on-board ports are up: each GPU's road out draws bright.
  fabricLive?: boolean;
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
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
      {/* The wiring sits under the blocks so each line ends at a block's
          edge. Every line joins two parts of the GPU baseboard; none runs
          up to the host's card slots. */}
      <g className="board-links" pointerEvents="none">
        {anatomy.links.map((l) => {
          const a = byId.get(l.a);
          const b = byId.get(l.b);
          if (!a || !b) return null;
          const look = regionLook?.(l.a);
          const live = l.kind === "nvlink" ? !!nvlinkLive : !!fabricLive;
          const color = l.kind === "nvlink" ? "#5a9ad6" : "var(--accent)";
          return (
            <line
              key={l.id}
              x1={rx(a) + a.w / 2}
              y1={ry(a) + a.h / 2}
              x2={rx(b) + b.w / 2}
              y2={ry(b) + b.h / 2}
              stroke={live ? color : "#3a4a5e"}
              strokeOpacity={live ? 0.8 : 0.45}
              strokeWidth={live ? 0.34 : 0.18}
              strokeDasharray={live ? undefined : "0.8 0.8"}
              style={look ? { opacity: look.opacity } : undefined}
            />
          );
        })}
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
      {/* Orientation: a logical map, host band above the GPU tray. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        HOST above · HGX B300 GPU TRAY below
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        GPU fabric ports are on the tray
      </text>
    </svg>
  );
}
