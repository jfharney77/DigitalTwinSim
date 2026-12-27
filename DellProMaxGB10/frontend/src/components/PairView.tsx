import type { PairAnatomy, UnitRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the pair is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback. The
// unit outlines are derived from the `-a` / `-b` id suffixes, and `traffic`
// draws what is crossing the cable, derived from region kinds: the model's
// second half once ("weights"), or each token's activations ("tokens").

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["memory", "cpu", "gpu", "storage", "nic", "cable", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export type CableTraffic = "none" | "tokens" | "weights";

function centre(r: UnitRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function PairView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  traffic = "none",
}: {
  anatomy: PairAnatomy;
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
  // What is crossing the cable at this step, if anything.
  traffic?: CableTraffic;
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
  const rx = (r: UnitRegion) => r.x + MARGIN;
  const ry = (r: UnitRegion) => r.y + MARGIN;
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
      {unitOutlines(anatomy)}
      {cableLabel(anatomy)}
      {traffic !== "none" && trafficPath(anatomy, traffic)}
      {/* Orientation: two mirrored units, one thing between them. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        LEFT — first unit
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — second unit, its own pool
      </text>
    </svg>
    </MapFrame>
  );
}

// A dashed outline around each unit, from the bounding box of the regions
// whose ids end in that unit's suffix. Derived, so a redrawn map keeps them.
function unitOutlines(anatomy: PairAnatomy) {
  return (["a", "b"] as const).map((suffix) => {
    const rs = anatomy.regions.filter((r) => r.id.endsWith(`-${suffix}`));
    if (rs.length === 0) return null;
    const x0 = Math.min(...rs.map((r) => r.x));
    const x1 = Math.max(...rs.map((r) => r.x + r.w));
    const y0 = Math.min(...rs.map((r) => r.y));
    const y1 = Math.max(...rs.map((r) => r.y + r.h));
    return (
      <g key={suffix} pointerEvents="none">
        <rect
          x={x0 + MARGIN - 1.2}
          y={y0 + MARGIN - 1.2}
          width={x1 - x0 + 2.4}
          height={y1 - y0 + 2.4}
          rx={1.4}
          fill="none"
          stroke="#3a4a5e"
          strokeWidth={0.25}
          strokeDasharray="1 0.8"
        />
        <text
          x={suffix === "a" ? x1 + MARGIN : x0 + MARGIN}
          y={y1 + MARGIN - 0.6}
          textAnchor={suffix === "a" ? "end" : "start"}
          fill="#8494aa"
          fontSize={1.6}
          letterSpacing={0.3}
        >
          {suffix === "a" ? "FIRST UNIT" : "SECOND UNIT"}
        </text>
      </g>
    );
  });
}

// The cable is drawn too thin to hold its own label, on purpose; name it
// just above, in the otherwise empty gap.
function cableLabel(anatomy: PairAnatomy) {
  const cable = anatomy.regions.find((r) => r.kind === "cable");
  if (!cable) return null;
  const c = centre(cable);
  return (
    <g pointerEvents="none">
      <text x={c.x} y={c.y - 2.4} textAnchor="middle" fill="#4fa0c9" fontSize={1.5}>
        one cable
      </text>
      <text x={c.x} y={c.y + 3.6} textAnchor="middle" fill="#8494aa" fontSize={1.4}>
        no switch
      </text>
    </g>
  );
}

// What crosses. Per token: activations leave the first unit's GPU, go
// through its adapter, along the cable, and into the second unit's GPU
// (dashed, thin). At the split: half the model leaves the first unit's
// drive and lands in the second unit's memory (solid, heavy). The vertical
// runs hug each unit's inner edge so they stay clear of the labels.
function trafficPath(anatomy: PairAnatomy, traffic: CableTraffic) {
  const one = (kind: RegionKind, suffix: string) =>
    anatomy.regions.find((r) => r.kind === kind && r.id.endsWith(`-${suffix}`));
  const weights = traffic === "weights";
  const from = weights ? one("storage", "a") : one("gpu", "a");
  const to = weights ? one("memory", "b") : one("gpu", "b");
  const na = one("nic", "a");
  const nb = one("nic", "b");
  if (!from || !to || !na || !nb) return null;
  const y = centre(na).y;
  const xa = na.x + na.w + MARGIN - 1.5;
  const xb = nb.x + MARGIN + 1.5;
  const start = weights
    ? `M ${centre(from).x} ${y}`
    : `M ${xa} ${centre(from).y} L ${xa} ${y}`;
  return (
    <path
      className="load-path"
      d={`${start} L ${xb} ${y} L ${xb} ${centre(to).y}`}
      fill="none"
      stroke="var(--accent)"
      strokeWidth={weights ? 1.1 : 0.4}
      strokeDasharray={weights ? undefined : "1.4 1"}
      pointerEvents="none"
    />
  );
}
