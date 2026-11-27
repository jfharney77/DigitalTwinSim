import type { DataPath, PathAnatomy, PathRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so the
// two servers are data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback. The two
// routes the payload can take are data too (anatomy.paths): the RDMA route
// is drawn solid while payload moves, and the socket route, the
// counterfactual, is drawn dashed and dim, so the detour through host RAM
// and the kernel is visible beside the route actually taken.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  application: { fill: "#1f2630", stroke: "#4a5a6e", text: "#9fb0c4" },
  kernelstack: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  hostmemory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  control: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  gpumemory: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  pcie: { fill: "#1a2230", stroke: "#3a4a5e", text: "#8fa3bd" },
  nic: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  link: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  application: "#2e3a48",
  kernelstack: "#4a2a24",
  hostmemory: "#3a2a4a",
  control: "#1d4555",
  gpumemory: "#4a3d18",
  pcie: "#2a3648",
  nic: "#24452e",
  link: "#1d4a45",
};

function centre(r: PathRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function PathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  moving,
  showPaths,
}: {
  anatomy: PathAnatomy;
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
  // True while payload is on the link: the RDMA route is drawn solid.
  moving?: boolean;
  // Which routes to draw: both on the map pages, none on the mini maps.
  // The default draws the socket route dim always and the RDMA route while
  // payload moves.
  showPaths?: "auto" | "both" | "none";
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: PathRegion) => r.x + MARGIN;
  const ry = (r: PathRegion) => r.y + MARGIN;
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
      role="img"
      aria-label={`${anatomy.name}: path map`}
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
      {routes(anatomy, moving ?? false, showPaths ?? "auto")}
      {/* Orientation: user space on top, the kernel between, hardware below. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ROWS — user space, kernel, hardware
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        solid: RDMA · dashed: socket
      </text>
    </svg>
  );
}

// A route as a polyline through the centres of the regions it visits, in
// order. Both routes come from anatomy.paths, so a redrawn map keeps them.
// The RDMA route runs along the lower part of the hardware row and the
// socket route along the upper part, so the two do not hide each other.
function routes(
  anatomy: PathAnatomy,
  moving: boolean,
  show: "auto" | "both" | "none",
) {
  if (show === "none") return null;
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const line = (path: DataPath) => {
    const first = byId.get(path.regionIds[0]);
    const y0 = first ? first.y : 0;
    const pts = path.regionIds
      .map((id) => byId.get(id))
      .filter((r): r is PathRegion => !!r)
      .map((r) => {
        const c = centre(r);
        // In the hardware row, offset the two routes vertically.
        const inRow = r.y === y0;
        const dy = inRow ? (path.kind === "rdma" ? r.h * 0.28 : -r.h * 0.12) : 0;
        return `${c.x} ${c.y + dy}`;
      });
    return `M ${pts.join(" L ")}`;
  };
  const socket = anatomy.paths.find((p) => p.kind === "socket");
  const rdma = anatomy.paths.find((p) => p.kind === "rdma");
  return (
    <g pointerEvents="none">
      {socket && (
        <path
          className="socket-path"
          d={line(socket)}
          fill="none"
          stroke="#8fa3bd"
          strokeOpacity={0.55}
          strokeWidth={0.35}
          strokeDasharray="1.2 1"
        />
      )}
      {rdma && (show === "both" || moving) && (
        <path
          className="rdma-path"
          d={line(rdma)}
          fill="none"
          stroke="var(--accent)"
          strokeWidth={0.7}
        />
      )}
    </g>
  );
}
