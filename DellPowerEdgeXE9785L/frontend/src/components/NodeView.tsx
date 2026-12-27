import type { LinkUse, NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { JOB_COLOURS, arrows } from "../linkUse";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven node floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.
// The Infinity Fabric mesh is drawn from `anatomy.links`: one line between
// the centres of each linked pair of regions, bright once `meshLive`.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "compute", "network", "storage", "coolant", "airflow", "power", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  meshLive,
  linkUse,
  linkJob,
}: {
  anatomy: NodeAnatomy;
  // True once the trace has trained the 28 links: the mesh draws bright.
  meshLive?: boolean;
  // A traffic pattern to draw on the trained mesh, by link id. Without it the
  // mesh draws as one state; with it, unused links fade and used ones carry an
  // arrowhead per direction.
  linkUse?: Map<string, LinkUse>;
  // A node split between jobs: the job index owning each link. Owned links
  // take their job's colour; links that cross jobs go faint.
  linkJob?: Map<string, number>;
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
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: anatomy.height,
    tourCamera,
  });
  const camera = tourCamera ?? panZoom.camera;
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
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
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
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
      {/* The mesh sits under the GPU blocks so each line ends at a block's
          edge; every line is one direct GPU-to-GPU link, none via a switch. */}
      <g className="mesh" pointerEvents="none">
        {anatomy.links.map((l) => {
          const a = byId.get(l.a);
          const b = byId.get(l.b);
          if (!a || !b) return null;
          const look = regionLook?.(l.a);
          const use = linkUse?.get(l.id);
          const job = linkJob?.get(l.id);
          const owned = job !== undefined;
          return (
            <line
              key={l.id}
              x1={rx(a) + a.w / 2}
              y1={ry(a) + a.h / 2}
              x2={rx(b) + b.w / 2}
              y2={ry(b) + b.h / 2}
              data-used={linkUse ? !!use : undefined}
              data-job={linkJob ? (job ?? "idle") : undefined}
              stroke={owned ? JOB_COLOURS[job] : meshLive ? "var(--accent)" : "#3a4a5e"}
              strokeOpacity={
                linkJob ? (owned ? 1 : 0.12) : linkUse ? (use ? 1 : 0.2) : meshLive ? 0.75 : 0.45
              }
              strokeWidth={owned ? 0.6 : use ? 0.45 : meshLive ? 0.32 : 0.18}
              strokeDasharray={meshLive ? undefined : "0.8 0.8"}
              style={look ? { opacity: look.opacity } : undefined}
            />
          );
        })}
        {linkUse &&
          anatomy.links.flatMap((l) => {
            const a = byId.get(l.a);
            const b = byId.get(l.b);
            const use = linkUse.get(l.id);
            if (!a || !b || !use) return [];
            const look = regionLook?.(l.a);
            return arrows(a, b, use.forward, use.backward).map((head, i) => (
              <path
                key={`${l.id}-${i}`}
                className="arrowhead"
                d="M 0.75 0 L -0.55 0.65 L -0.2 0 L -0.55 -0.65 Z"
                transform={`translate(${head.x + MARGIN} ${head.y + MARGIN}) rotate(${head.angle})`}
                fill="var(--accent)"
                style={look ? { opacity: look.opacity } : undefined}
              />
            ));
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
            {...a11yMap.region(r.id)}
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
      {/* Orientation: top-down into the node, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — NVMe bay &amp; residual fans
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — per-GPU NICs &amp; busbar
      </text>
    </svg>
    </MapFrame>
  );
}
