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

export interface Outage {
  unitDown: boolean;
  cableDown: boolean;
  halfGb: number;
  modelGb: number;
  poolGb: number;
}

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
  outage,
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
  // The peer-lost scenario only: what has dropped out, and the part of a
  // model the first unit holds and cannot use.
  outage?: Outage;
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
        const dropped =
          !!outage &&
          ((outage.unitDown && r.id.endsWith("-b")) ||
            (outage.cableDown && r.kind === "cable"));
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
              fill={dropped ? "none" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={dropped && !isSel ? "#5b6b80" : stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={dropped ? "0.8 0.8" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : dropped ? "#8494aa" : style.text}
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
                fill={isSel || isActive ? "var(--accent)" : dropped ? "#8494aa" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {outage && outage.halfGb > 0 && halfModel(anatomy, outage)}
      {unitOutlines(anatomy, outage?.unitDown)}
      {cableLabel(anatomy, outage?.cableDown)}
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
function unitOutlines(anatomy: PairAnatomy, secondDown?: boolean) {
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
          {suffix === "a" ? "FIRST UNIT" : secondDown ? "UNIT 2 · DOWN" : "SECOND UNIT"}
        </text>
      </g>
    );
  });
}

// The surviving pool drawn holding part of a model: hatched across the share
// of the unit's memory those gigabytes take.
function halfModel(anatomy: PairAnatomy, outage: Outage) {
  const pool = anatomy.regions.find((r) => r.kind === "memory" && r.id.endsWith("-a"));
  if (!pool) return null;
  const w = pool.w * Math.min(1, outage.halfGb / outage.poolGb);
  const x = pool.x + MARGIN;
  const h = pool.h * 0.42;
  const y = pool.y + MARGIN + pool.h - h - 0.4;
  return (
    <g pointerEvents="none" className="half-model">
      <defs>
        <pattern
          id="half-model-hatch"
          width={1.4}
          height={1.4}
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(45)"
        >
          <line x1={0} y1={0} x2={0} y2={1.4} stroke="#8494aa" strokeWidth={0.5} />
        </pattern>
      </defs>
      <rect x={x + 0.4} y={y} width={w - 0.4} height={h} fill="url(#half-model-hatch)" stroke="#8494aa" strokeWidth={0.2} />
      <rect x={x + 1} y={y + h / 2 - 1.3} width={21} height={2.6} rx={0.4} fill="#0d1420" />
      <text x={x + 11.5} y={y + h / 2 + 0.55} textAnchor="middle" fill="#dbe4f0" fontSize={1.5}>
        half a model: {outage.halfGb} of {outage.modelGb} GB
      </text>
    </g>
  );
}

// The cable is drawn too thin to hold its own label, on purpose; name it
// just above, in the otherwise empty gap.
function cableLabel(anatomy: PairAnatomy, down?: boolean) {
  const cable = anatomy.regions.find((r) => r.kind === "cable");
  if (!cable) return null;
  const c = centre(cable);
  return (
    <g pointerEvents="none">
      <text x={c.x} y={c.y - 2.4} textAnchor="middle" fill="#4fa0c9" fontSize={1.5}>
        {down ? "link down" : "one cable"}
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
