import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";

// Data-driven server floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code. The `active`
// set lights regions up during power-on playback. The dashed outline is the
// liquid loop's reach, derived from the two coolant regions: what is drawn
// inside it has a cold plate, and what is drawn outside it is air cooled.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  gpu: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  nvswitch: { fill: "#2b2414", stroke: "#6b5a2b", text: "#d6bf68" },
  cpu: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  memory: { fill: "#1f2433", stroke: "#404a66", text: "#7a8ab5" },
  board: { fill: "#232323", stroke: "#4d4d4d", text: "#a0a0a0" },
  network: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  coolant: { fill: "#10233a", stroke: "#2e5580", text: "#5a9ad6" },
  airflow: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  gpu: "#4a3318",
  nvswitch: "#4a3f18",
  cpu: "#3a3355",
  memory: "#2f3a55",
  board: "#3a3a3a",
  network: "#24452e",
  storage: "#3a2a4a",
  coolant: "#173a60",
  airflow: "#1d4a45",
  power: "#4a2a24",
  management: "#1d4555",
};

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  flowing,
}: {
  anatomy: ServerAnatomy;
  // True while coolant flows: the loop outline draws bright.
  flowing?: boolean;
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
  const rx = (r: ServerRegion) => r.x + MARGIN;
  const ry = (r: ServerRegion) => r.y + MARGIN;
  // The loop's reach: the box between the coolant bands, from the data.
  const bands = anatomy.regions.filter((r) => r.kind === "coolant");
  const loop =
    bands.length === 2
      ? (() => {
          const [top, bottom] = [...bands].sort((a, b) => a.y - b.y);
          return {
            x: Math.max(top.x, bottom.x),
            y: top.y + top.h,
            w: Math.min(top.x + top.w, bottom.x + bottom.w) - Math.max(top.x, bottom.x),
            h: bottom.y - (top.y + top.h),
          };
        })()
      : null;
  const loopLook = bands[0] ? regionLook?.(bands[0].id) : undefined;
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
      {/* The liquid loop's reach, under the blocks: inside is cold-plated. */}
      {loop && (
        <rect
          className="loop-reach"
          pointerEvents="none"
          x={loop.x + MARGIN}
          y={loop.y + MARGIN}
          width={loop.w}
          height={loop.h}
          fill={flowing ? "#10233a" : "none"}
          fillOpacity={flowing ? 0.35 : 0}
          stroke={flowing ? "#5a9ad6" : "#2e5580"}
          strokeOpacity={flowing ? 0.9 : 0.6}
          strokeWidth={0.25}
          strokeDasharray="1 0.8"
          style={loopLook ? { opacity: loopLook.opacity } : undefined}
        />
      )}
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
      {/* Orientation: top-down plan, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FRONT — NVMe bay &amp; twelve fans
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — PCIe slots, power supplies, coolant hoses
      </text>
    </svg>
  );
}
