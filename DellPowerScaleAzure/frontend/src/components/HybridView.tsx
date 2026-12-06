import type { ClusterAnatomy, ClusterRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// bigger estate is data (anatomy.py), not code — same principle as the other
// twins' ChassisView/RackView/FabricView. The `active` set lights regions up
// during playback.
//
// Three things are derived from region *kinds*, never ids:
//   - the two `namespace` regions get the continuous-band treatment and a
//     glow when active, because they are the same file system twice;
//   - rented things (`vm`, `manageddisk`, `platform`) are drawn with a dashed
//     outline, so "replaced below the machine row" is visible at a glance;
//   - while `replicating`, a dashed flow line runs from the left namespace,
//     through the `replication` block, to the right namespace, and a wire
//     runs through the `link` block between the machine rows.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["client", "protocol", "namespace", "node", "media", "facility", "vm", "manageddisk", "platform", "replication", "link"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently doing work in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// Rented, not owned: drawn dashed.
const RENTED: ReadonlySet<RegionKind> = new Set(["vm", "manageddisk", "platform"]);

export function HybridView({
  anatomy,
  active,
  selected,
  replicating,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
}: {
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  selected?: string | null;
  // True while a SyncIQ run is sending data over the WAN link — draws the
  // flow line between the namespaces and the wire through the link.
  replicating?: boolean;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates, and a per-region
  // look (ghosting + peel offset). Without them the map draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };  // Drawn over the regions' wires (the FlowLayer's markers).
  overlay?: React.ReactNode;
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
  const rx = (r: ClusterRegion) => r.x + MARGIN;
  const ry = (r: ClusterRegion) => r.y + MARGIN;
  // The full frame is W x (H + 6.5): the map, its outline margin, and two
  // caption lines below. A camera box's size scales into that frame (so
  // every zoom keeps the frame's aspect), but its centre is placed where the
  // map actually draws it (map coords + MARGIN), then the box is clamped to
  // the frame. Scaling the position too would drift the view by up to ~9
  // units toward the bottom of the map and frame the wrong regions. The
  // whole-map box still clamps to exactly the default viewBox (no jump on
  // the first tween).
  const FULL_H = H + 6.5;
  const sx = W / anatomy.width;
  const sy = FULL_H / anatomy.height;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), Math.max(lo, hi));
  let viewBox = `0 0 ${W} ${FULL_H}`;
  if (camera) {
    const vw = Math.min(camera.w * sx, W);
    const vh = Math.min(camera.h * sy, FULL_H);
    const vx = clamp(camera.x + camera.w / 2 + MARGIN - vw / 2, 0, W - vw);
    const vy = clamp(camera.y + camera.h / 2 + MARGIN - vh / 2, 0, FULL_H - vh);
    viewBox = `${vx} ${vy} ${vw} ${vh}`;
  }

  const ofKind = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const namespaces = ofKind("namespace").sort((a, b) => a.x - b.x);
  const replication = ofKind("replication")[0];
  const link = ofKind("link")[0];
  const nodes = ofKind("node");
  const vms = ofKind("vm");
  const namespaceActive = namespaces.every((r) => active?.has(r.id) ?? false);
  const cy = (r: ClusterRegion) => ry(r) + r.h / 2;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: an on-premises cluster on the left, the Azure cluster on the right, SyncIQ and the WAN link between`}
      onClick={() => onSelect?.(null)}
    >
      <defs>
        {/* Soft glow for the one shape that spans every node. */}
        <filter id="ns-glow" x="-20%" y="-60%" width="140%" height="220%">
          <feGaussianBlur stdDeviation="0.9" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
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

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isNamespace = r.kind === "namespace";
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
            ? isNamespace
              ? "#5fc4d4"
              : "var(--accent)"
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
              rx={isNamespace ? 1.4 : 0.8}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : isNamespace ? 0.4 : 0.25}
              opacity={isNamespace ? 0.92 : 1}
              strokeDasharray={RENTED.has(r.kind) ? "1.1 0.7" : undefined}
              filter={isNamespace && isActive ? "url(#ns-glow)" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isSel || isActive ? (isNamespace ? "#8fe3f0" : "var(--accent)") : style.text}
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
                fill={isSel || isActive ? (isNamespace ? "#8fe3f0" : "var(--accent)") : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Replication in flight: namespace to namespace through SyncIQ, and
          the wire between the machine rows through the link. */}
      {replicating && namespaces.length === 2 && replication && (
        <g
          stroke="#c9a94f"
          strokeWidth={0.5}
          fill="none"
          strokeDasharray="1.6 1"
          pointerEvents="none"
        >
          <line
            x1={rx(namespaces[0]) + namespaces[0].w}
            y1={cy(replication)}
            x2={rx(replication)}
            y2={cy(replication)}
          />
          <line
            x1={rx(replication) + replication.w}
            y1={cy(replication)}
            x2={rx(namespaces[1])}
            y2={cy(replication)}
          />
        </g>
      )}
      {replicating && link && nodes.length > 0 && vms.length > 0 && (
        <g stroke="#d69a4f" strokeWidth={0.7} fill="none" pointerEvents="none">
          <line
            x1={Math.max(...nodes.map((n) => rx(n) + n.w))}
            y1={cy(link)}
            x2={rx(link)}
            y2={cy(link)}
          />
          <line
            x1={rx(link) + link.w}
            y1={cy(link)}
            x2={Math.min(...vms.map((v) => rx(v)))}
            y2={cy(link)}
          />
        </g>
      )}
      {overlay}
      {/* Orientation. Two lines — side by side the captions overran. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ON-PREMISES ← the same OneFS → AZURE (rented blocks are dashed)
      </text>
      <text
        x={MARGIN}
        y={H + 5.2}
        fill={namespaceActive ? "#5fc4d4" : "#8494aa"}
        fontSize={1.7}
        letterSpacing={0.3}
      >
        SAME ABOVE THE MACHINE ROW — replaced from the machines down
      </text>
    </svg>
    </MapFrame>
  );
}
