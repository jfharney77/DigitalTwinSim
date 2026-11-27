import type { ChainAnatomy, ChainRegion, RegionKind } from "../types";

// Data-driven renderer for the signal chain: draws whatever regions the
// backend sends, so the layout is data (anatomy.py), not code. The arrows
// along the path are derived from region kinds, in signal order, and the one
// region of kind "timing" (the thing that starts a scan-out) is marked. The
// "history" region is drawn dashed and is never lit by the trace.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  render: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  buffer: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  timing: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  policy: { fill: "#2b2414", stroke: "#6b5a2a", text: "#c9a45a" },
  link: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  scaler: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  history: { fill: "#0d1420", stroke: "#4a566a", text: "#6f8098" },
  tcon: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  panel: { fill: "#05070a", stroke: "#27313f", text: "#6f8098" },
  backlight: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  render: "#2f3a4a",
  buffer: "#3a3355",
  timing: "#1d4555",
  policy: "#4a3d1c",
  link: "#24425e",
  scaler: "#24452e",
  history: "#0d1420",
  tcon: "#3a2a4a",
  panel: "#1c2530",
  backlight: "#5a2c22",
};

// The path a frame takes, by kind. Anything not listed is off the path.
const PATH_KINDS: RegionKind[] = [
  "render",
  "buffer",
  "timing",
  "link",
  "scaler",
  "tcon",
  "panel",
];

// Split a label on its " · " separators, and a part too long for a narrow
// block on its spaces, so every block keeps a readable name.
function wrap(label: string, width: number): string[] {
  return label.split(" · ").flatMap((part) =>
    part.length * 0.58 * 1.2 > width - 1.2 ? part.split(" ") : [part],
  );
}

export function ChainView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: ChainAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: ChainRegion) => r.x + MARGIN;
  const ry = (r: ChainRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // The signal path, derived from kinds: one region per kind, in order.
  const path = PATH_KINDS.map((k) =>
    anatomy.regions.find((r) => r.kind === k),
  ).filter((r): r is ChainRegion => !!r);
  const link = anatomy.regions.find((r) => r.kind === "link");
  const midY = link ? ry(link) + link.h / 2 : H / 2;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} map: a frame's path from the game and GPU, through the cable, to the monitor's scaler, timing controller and panel. The one block that starts a scan-out is on the GPU's side of the cable.`}
      onClick={() => onSelect?.(null)}
    >
      <defs>
        <marker
          id="chain-arrow"
          viewBox="0 0 6 6"
          refX="5"
          refY="3"
          markerWidth="4"
          markerHeight="4"
          orient="auto"
        >
          <path d="M0 0 L6 3 L0 6 z" fill="context-stroke" />
        </marker>
      </defs>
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
      {path.slice(0, -1).map((a, i) => {
        const b = path[i + 1];
        const lit = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={lit ? "chain-link chain-link-live" : "chain-link"}
            x1={rx(a) + a.w + 0.2}
            y1={midY}
            x2={rx(b) - 0.4}
            y2={midY}
            stroke={lit ? "var(--accent)" : "#3a4658"}
            strokeWidth={lit ? 0.45 : 0.3}
            markerEnd="url(#chain-arrow)"
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const isHistory = r.kind === "history";
        const lines = wrap(r.label, r.w);
        const longest = Math.max(...lines.map((l) => l.length), 1);
        const hSize = Math.min(1.7, r.h * 0.4, (r.w - 1.2) / (longest * 0.58));
        const showLabel = hSize >= 0.75;
        const fill = isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill;
        const textFill = isSel || isActive ? "var(--accent)" : style.text;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const lineH = hSize * 1.25;
        const top =
          r.h < 12
            ? ry(r) + r.h / 2 - ((lines.length - 1) * lineH) / 2 + hSize * 0.35
            : ry(r) + 2.8;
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
              fill={fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isHistory ? "1 0.7" : undefined}
            />
            {showLabel &&
              lines.map((line, i) => (
                <text
                  key={i}
                  x={rx(r) + r.w / 2}
                  y={top + i * lineH}
                  textAnchor="middle"
                  fill={textFill}
                  fontSize={hSize}
                  letterSpacing={0.08}
                >
                  {line}
                </text>
              ))}
            {r.kind === "timing" && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={textFill}
                fontSize={1.15}
                className="chain-trigger"
              >
                scan trigger
              </text>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the computer: the GPU starts each scan
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the monitor: it follows
      </text>
    </svg>
  );
}
