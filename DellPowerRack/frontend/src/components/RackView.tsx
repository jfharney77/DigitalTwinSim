import type { RackAnatomy, RackId, RackRegion, RegionKind } from "../types";

// Data-driven site renderer: draws whatever regions the backend sends, so a
// different set of racks is data (anatomy.py), not code. Two things are
// derived here rather than drawn by hand. Each rack's outline comes from the
// regions that name it in `rack`, so "the rack is the unit" is visible. And
// the short lines at the rack edges come from the anatomy's `site`
// connections, the only ones made at the customer's site; with a `made` set
// they are drawn heavy once the trace has made them.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  dock: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  compute: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  switch: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  storage: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  cabling: { fill: "#1f2630", stroke: "#46556a", text: "#8a9bb0" },
  cdu: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  air: { fill: "#1f2630", stroke: "#46556a", text: "#8a9bb0" },
  sitepower: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  sitenetwork: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  facility: { fill: "#12232e", stroke: "#2e4c66", text: "#5a8fc9" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  dock: "#4a3d18",
  power: "#4a2a24",
  management: "#1d4555",
  compute: "#3a3355",
  switch: "#24452e",
  storage: "#2e3370",
  cabling: "#2f3a48",
  cdu: "#1d4a45",
  air: "#2f3a48",
  sitepower: "#4a2a24",
  sitenetwork: "#24452e",
  facility: "#1d3a55",
};

const RACK_TITLE: Record<RackId, string> = {
  compute: "COMPUTE",
  network: "NETWORKING",
  storage: "STORAGE",
};

export function RackView({
  anatomy,
  active,
  made,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: RackAnatomy;
  active?: Set<string>;
  // Ids of connections the trace has made so far. Without it (the anatomy
  // and catalog pages) the site landings are drawn as plain guides.
  made?: Set<string>;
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
  const rx = (r: RackRegion) => r.x + MARGIN;
  const ry = (r: RackRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name}: three racks and the site services around them`}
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
      {(["compute", "network", "storage"] as RackId[]).map((rack) => {
        const rs = anatomy.regions.filter((r) => r.rack === rack);
        if (rs.length === 0) return null;
        const x0 = Math.min(...rs.map((r) => r.x));
        const y0 = Math.min(...rs.map((r) => r.y));
        const x1 = Math.max(...rs.map((r) => r.x + r.w));
        const y1 = Math.max(...rs.map((r) => r.y + r.h));
        return (
          <g key={rack} pointerEvents="none">
            <rect
              x={x0 + MARGIN - 0.7}
              y={y0 + MARGIN - 0.7}
              width={x1 - x0 + 1.4}
              height={y1 - y0 + 1.4}
              rx={1}
              fill="none"
              stroke="#5a6b82"
              strokeWidth={0.35}
            />
            <text
              x={x0 + MARGIN}
              y={y1 + MARGIN + 2.3}
              textAnchor="start"
              fill="#5a6b82"
              fontSize={1.5}
              letterSpacing={0.3}
            >
              {RACK_TITLE[rack]}
            </text>
          </g>
        );
      })}
      {anatomy.connections
        .filter((c) => c.scope === "site")
        .map((c) => {
          const svc = anatomy.regions.find((r) => r.id === c.source);
          const dock = anatomy.regions.find((r) => r.id === c.target);
          if (!svc || !dock) return null;
          const x = dock.x + dock.w / 2 + MARGIN;
          const fromAbove = svc.y < dock.y;
          const yDock = (fromAbove ? dock.y : dock.y + dock.h) + MARGIN;
          const ySvc = (fromAbove ? svc.y + svc.h : svc.y) + MARGIN;
          const isMade = made?.has(c.id) ?? false;
          return (
            <line
              key={c.id}
              className={isMade ? "site-landing site-landing-made" : "site-landing"}
              x1={x}
              y1={ySvc}
              x2={x}
              y2={yDock}
              stroke={isMade ? "var(--accent)" : "#46556a"}
              strokeWidth={isMade ? 0.7 : 0.3}
              strokeDasharray={isMade ? undefined : "0.8 0.6"}
              pointerEvents="none"
            />
          );
        })}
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
      {/* Orientation: the site's services are outside the racks. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        OUTLINES — factory-built and tested
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        EDGE LINES — the site's only connections
      </text>
    </svg>
  );
}
