import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";
import {
  balanceMark, bankArrows, exitArrows, pressureColumn, seamTicks, squareLaw, VENT_K,
  type Arrow, type BankFlow,
} from "../airGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven airflow-map renderer: draws whatever regions the backend sends,
// so the tower is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback, and
// `flow` draws the air: an arrow pointing inward at every lit fan bank and
// outward at every lit vent, its length the airflow as a share of full speed.
// Directions come from each region's kind and position, never from a table,
// so a redrawn map keeps its arrows.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["filter", "fan", "radiator", "cpu", "memory", "board", "gpu", "supply", "vent"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  flow,
  banks,
  exits,
  pressurePa,
  unfilteredCfm,
  layout,
  clogged,
}: {
  anatomy: TowerAnatomy;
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
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // Airflow as a share of full speed, 0..1. Drawn as arrows at fans and vents.
  flow?: number;
  // DCI-181: each bank's own air, drawn as arrows as wide as the flow. With
  // banks passed, these replace the share-of-full-speed arrows.
  banks?: BankFlow[];
  // What leaves at the rear: the two passive openings and any added fan.
  exits?: { rear: number; slot: number; fanOut: number };
  // Case pressure above the room: the column, the square law and seam ticks.
  pressurePa?: number;
  unfilteredCfm?: number;
  // The fan layout being drawn when it is not the trace's (captions follow it).
  layout?: string;
  // Filter region id -> percent of its bank's flow lost: drawn hatched.
  clogged?: Record<string, number>;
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
  const rx = (r: TowerRegion) => r.x + MARGIN;
  const ry = (r: TowerRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} airflow map`}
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
      {clogged && hatches(anatomy, clogged)}
      {!banks && flow !== undefined && flow > 0 && airArrows(anatomy, active, flow)}
      {overlay}
      {pressurePa !== undefined && (
        <>
          {seams(anatomy, pressurePa, unfilteredCfm ?? 0)}
          {gauge(pressurePa)}
        </>
      )}
      {banks && sizedArrows(anatomy, banks, exits)}
      {(unfilteredCfm ?? 0) > 0 && (
        <text x={93 + MARGIN} y={24 + MARGIN} textAnchor="end" fill="var(--core-hot)" fontSize={1.8}>
          {`${unfilteredCfm} CFM unfiltered`}
        </text>
      )}
      {/* Orientation: air enters on three faces and leaves on the fourth. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {layout === "flipped" ? "TOP, BOTTOM — turned round to exhaust" : "FRONT, TOP, BOTTOM — every fan blows in"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {layout === "add-rear-fan"
          ? "REAR — one added fan; pressure does the rest"
          : layout === "flipped"
            ? "REAR — no fan; air comes in"
            : "REAR — no fan; pressure pushes the air out"}
      </text>
    </svg>
    </MapFrame>
  );
}

// A dirty filter: diagonal strokes across it, closer together the more of its
// flow is lost, with the figure beside it.
function hatches(anatomy: TowerAnatomy, clogged: Record<string, number>) {
  return anatomy.regions
    .filter((r) => (clogged[r.id] ?? 0) > 0)
    .map((r) => {
      const lost = clogged[r.id];
      const x = r.x + MARGIN;
      const y = r.y + MARGIN;
      const gap = 40 / lost; // 25% -> 1.6, 50% -> 0.8
      const lines: string[] = [];
      for (let k = gap; k < r.w + r.h; k += gap) {
        // the segment of the line x + y = k that lies inside the rectangle
        const x1 = Math.max(0, k - r.h);
        const x2 = Math.min(r.w, k);
        lines.push(`M${x + x1},${y + k - x1}L${x + x2},${y + k - x2}`);
      }
      return (
        <g key={r.id} className="filter-hatch" data-clogged={r.id} pointerEvents="none">
          <path d={lines.join("")} stroke="#e0b070" strokeWidth={0.25} fill="none" />
          {/* a plate so the filter's name stays readable over the hatch */}
          <rect x={x + r.w / 2 - 8} y={y + 0.4} width={16} height={r.h - 0.8} rx={0.4} fill="#0d1420" />
          <text x={x + r.w / 2} y={y + r.h / 2 + 0.55} textAnchor="middle" fill="#cdd6e3" fontSize={1.6}>
            {r.label}
          </text>
          <text x={x + r.w + 1} y={y + r.h / 2 + 0.55} fill="#e0b070" fontSize={1.6}>
            {`${lost}% lost`}
          </text>
        </g>
      );
    });
}

// DCI-181: one arrow, its shaft as wide as its air, with the figure beside it.
function flowArrow(a: Arrow) {
  const len = Math.hypot(a.x2 - a.x1, a.y2 - a.y1);
  const ux = (a.x2 - a.x1) / len;
  const uy = (a.y2 - a.y1) / len;
  const head = 0.9 + a.width * 0.9;
  const bx = a.x2 - ux * head + MARGIN;
  const by = a.y2 - uy * head + MARGIN;
  const half = head * 0.6;
  return (
    <g key={a.id}>
      <line x1={a.x1 + MARGIN} y1={a.y1 + MARGIN} x2={bx} y2={by} stroke="var(--accent)" strokeWidth={a.width} />
      <polygon
        points={`${a.x2 + MARGIN},${a.y2 + MARGIN} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`}
        fill="var(--accent)"
      />
      <text
        data-cfm={a.id}
        x={a.labelX + MARGIN}
        y={a.labelY + MARGIN}
        textAnchor={a.anchor}
        fill="#cdd6e3"
        fontSize={1.6}
      >
        {`${a.cfm} CFM`}
      </text>
    </g>
  );
}

function sizedArrows(
  anatomy: TowerAnatomy,
  banks: BankFlow[],
  exits: { rear: number; slot: number; fanOut: number } | undefined,
) {
  const mark = exits ? balanceMark(banks, exits.rear, exits.slot, exits.fanOut) : null;
  return (
    <g className="air-arrows" pointerEvents="none">
      {bankArrows(anatomy.regions, banks).map(flowArrow)}
      {exits && exitArrows(anatomy.regions, exits.rear, exits.slot, exits.fanOut).map(flowArrow)}
      {mark && (
        <g>
          <path
            d={`M${83.8 + MARGIN},${27.6 + MARGIN} l0.7,0.8 l1.4,-1.8`}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={0.35}
          />
          <text x={92 + MARGIN} y={28.4 + MARGIN} textAnchor="end" fill="#cdd6e3" fontSize={1.5}>
            {mark}
          </text>
        </g>
      )}
    </g>
  );
}

function seams(anatomy: TowerAnatomy, pa: number, unfiltered: number) {
  return (
    <g className="seam-ticks" pointerEvents="none">
      {seamTicks(anatomy, pa, unfiltered).map((t, i) => {
        const x2 = t.x2 + MARGIN;
        const y2 = t.y2 + MARGIN;
        const len = Math.hypot(t.x2 - t.x1, t.y2 - t.y1);
        const ux = (t.x2 - t.x1) / len;
        const uy = (t.y2 - t.y1) / len;
        const color = t.inward ? "var(--alarm)" : "var(--accent)";
        return (
          <path
            key={i}
            data-inward={t.inward}
            d={`M${t.x1 + MARGIN},${t.y1 + MARGIN}L${x2},${y2}M${x2 - ux * 0.7 - uy * 0.6},${y2 - uy * 0.7 + ux * 0.6}L${x2},${y2}L${x2 - ux * 0.7 + uy * 0.6},${y2 - uy * 0.7 - ux * 0.6}`}
            fill="none"
            stroke={color}
            strokeWidth={0.3}
          />
        );
      })}
    </g>
  );
}

// The pressure column (0 to 16 Pa) and the square law it rides, in the free
// band below the rear vents.
function gauge(pa: number) {
  const column = pressureColumn(pa);
  const TOP = 46;
  const BASE = 59;
  const full = BASE - TOP;
  const x = 90 + MARGIN;
  const h = column.negative ? Math.max(0.8, column.h * full) : column.h * full;
  // the sparkline: flow to the right, pressure upward
  const sx = (cfm: number) => 94 + MARGIN + (cfm / (4 * VENT_K)) * 5.6;
  const sy = (p: number) => BASE + MARGIN - (p / 16) * full;
  const q = VENT_K * Math.sqrt(Math.abs(pa));
  const color = column.negative ? "var(--alarm)" : "var(--accent)";
  return (
    <g className="pressure-gauge" pointerEvents="none">
      <rect x={x} y={TOP + MARGIN} width={2} height={full} fill="none" stroke="#3a4a60" strokeWidth={0.25} />
      {h > 0 && (
        <rect x={x} y={column.negative ? BASE + MARGIN : BASE + MARGIN - h} width={2} height={h} fill={color} />
      )}
      <line x1={x - 0.6} y1={BASE + MARGIN} x2={x + 2.6} y2={BASE + MARGIN} stroke="#8494aa" strokeWidth={0.25} />
      <text data-pa="true" x={92.5 + MARGIN} y={TOP + MARGIN - 1} textAnchor="end" fill={column.negative ? "var(--core-hot)" : "#cdd6e3"} fontSize={1.7}>
        {column.label}
      </text>
      <polyline
        points={squareLaw().map(([cfm, p]) => `${sx(cfm)},${sy(p)}`).join(" ")}
        fill="none"
        stroke="#8494aa"
        strokeWidth={0.25}
      />
      <circle cx={sx(q)} cy={sy(Math.abs(pa))} r={0.55} fill={color} />
      <text x={99.5 + MARGIN} y={62.8 + MARGIN} textAnchor="end" fill="#8494aa" fontSize={1.3}>
        p = (Q / 120)²
      </text>
    </g>
  );
}

// The air, drawn where it moves. A fan bank's arrow points into the case from
// whichever face the bank sits on; a vent's arrow points out of the rear.
function airArrows(anatomy: TowerAnatomy, active: Set<string> | undefined, flow: number) {
  const share = Math.max(0, Math.min(1, flow));
  const len = 2.5 + 6 * share;
  const arrows: { id: string; x1: number; y1: number; x2: number; y2: number; out: boolean }[] = [];
  for (const r of anatomy.regions) {
    if (active && !active.has(r.id)) continue;
    const cx = r.x + MARGIN + r.w / 2;
    const cy = r.y + MARGIN + r.h / 2;
    if (r.kind === "vent") {
      const x = r.x + MARGIN + r.w;
      arrows.push({ id: r.id, x1: x - 1, y1: cy, x2: x - 1 + len * 0.5, y2: cy, out: true });
    } else if (r.kind === "fan") {
      if (r.h > r.w) {
        // tall bank on the front face: blows toward the rear
        const x = r.x + MARGIN + r.w;
        arrows.push({ id: r.id, x1: x + 0.6, y1: cy, x2: x + 0.6 + len, y2: cy, out: false });
      } else if (r.y < anatomy.height / 2) {
        // roof bank: blows down, drawn below the radiator it blows through
        const y = r.y + MARGIN + r.h;
        arrows.push({ id: r.id, x1: cx, y1: y + 5.4, x2: cx, y2: y + 5.4 + len * 0.4, out: false });
      } else {
        // floor bank: blows up
        const y = r.y + MARGIN;
        arrows.push({ id: r.id, x1: cx, y1: y - 0.6, x2: cx, y2: y - 0.6 - len * 0.6, out: false });
      }
    }
  }
  return (
    <g className="air-arrows" pointerEvents="none">
      <defs>
        <marker id="air-head" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto">
          <path d="M0,0 L6,3 L0,6 z" fill="var(--accent)" />
        </marker>
      </defs>
      {arrows.map((a) => (
        <line
          key={a.id}
          x1={a.x1}
          y1={a.y1}
          x2={a.x2}
          y2={a.y2}
          stroke="var(--accent)"
          strokeWidth={0.45}
          markerEnd="url(#air-head)"
        />
      ))}
    </g>
  );
}
