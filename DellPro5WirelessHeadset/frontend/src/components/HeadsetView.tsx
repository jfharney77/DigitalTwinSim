import type { HeadsetAnatomy, HeadsetRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. The headset's outline and the pack
// bay's are derived from each region's `zone` field. A link is drawn dashed
// until both of its ends are lit, solid while both are lit, and heavy in the
// accent colour while charge is moving along it at this step. The pack block
// carries a level: the twin's estimate of capacity left.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Outlines, outermost first: the headset holds the bay and the loads.
const OUTLINES: { label: string; zones: string[]; pad: number }[] = [
  { label: "HEADSET", zones: ["bay", "headset"], pad: 2.6 },
  { label: "PACK BAY", zones: ["bay"], pad: 1.2 },
];

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["charger", "battery", "soc", "driver", "mode", "model", "usb", "host"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  charge: "#c9a94f",
  swap: "#c97a6a",
  supply: "#8f8fe0",
  radio: "#6fb7c9",
};

// What the pack block shows of the trace's current step.
export interface PackGauge {
  capacityPct: number;
  capacityMah: number;
  packsFitted: number;
}

// Join two boxes edge to edge along the horizontal axis, whichever is left.
function ends(a: HeadsetRegion, b: HeadsetRegion) {
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function outlineBox(regions: HeadsetRegion[], zones: string[]) {
  const rs = regions.filter((r) => zones.includes(r.zone));
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function HeadsetView({
  anatomy,
  active,
  flow,
  gauge,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: HeadsetAnatomy;
  active?: Set<string>;
  // Region ids charge is moving between at this step (a subset of active).
  flow?: Set<string>;
  // The pack's level at this step; absent on pages with no trace.
  gauge?: PackGauge | null;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r] as const));
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: HeadsetRegion) => r.x + MARGIN;
  const ry = (r: HeadsetRegion) => r.y + MARGIN;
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
      aria-label={
        gauge
          ? `${anatomy.name} map. The pack in the bay holds ${gauge.capacityPct.toFixed(1)} percent of its rated capacity, ${Math.round(gauge.capacityMah)} mAh, by the twin's estimate. Packs fitted so far: ${gauge.packsFitted}.`
          : `${anatomy.name} map`
      }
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
      {OUTLINES.map(({ label, zones, pad }) => {
        const b = outlineBox(anatomy.regions, zones);
        if (!b) return null;
        return (
          <g key={label} className="zone-outline">
            <rect
              x={b.x0 + MARGIN - pad}
              y={b.y0 + MARGIN - pad}
              width={b.x1 - b.x0 + 2 * pad}
              height={b.y1 - b.y0 + 2 * pad}
              rx={1.2}
              fill="#111a28"
              stroke="#34465e"
              strokeWidth={0.3}
              strokeDasharray="1 0.6"
            />
            <text
              x={b.x0 + MARGIN - pad + 0.6}
              y={b.y1 + MARGIN + pad + 1.6}
              fill="#8494aa"
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {label}
            </text>
          </g>
        );
      })}
      {anatomy.links.map((link) => {
        const a = byId.get(link.a);
        const b = byId.get(link.b);
        if (!a || !b) return null;
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const carrying = (flow?.has(a.id) ?? false) && (flow?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={carrying ? "pack-link pack-link-flow" : live ? "pack-link pack-link-live" : "pack-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={carrying ? "var(--accent)" : live ? LINK_COLOR[link.kind] ?? "#8f8fe0" : "#2a3648"}
            strokeWidth={carrying ? 0.7 : live ? 0.35 : 0.2}
            strokeDasharray={live || carrying ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const level = r.id === "pack" && gauge ? gauge : null;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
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
            {level && (
              <g className="pack-gauge">
                <rect
                  x={rx(r) + 4}
                  y={ry(r) + 5}
                  width={r.w - 8}
                  height={r.h - 12}
                  rx={0.5}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.25}
                />
                <rect
                  className="pack-gauge-level"
                  x={rx(r) + 4.3}
                  y={ry(r) + 5.3 + (r.h - 12.6) * (1 - level.capacityPct / 100)}
                  width={r.w - 8.6}
                  height={(r.h - 12.6) * (level.capacityPct / 100)}
                  fill="var(--accent)"
                  opacity={0.75}
                />
                <line
                  x1={rx(r) + 2.8}
                  x2={rx(r) + r.w - 2.8}
                  y1={ry(r) + 5.3 + (r.h - 12.6) * 0.2}
                  y2={ry(r) + 5.3 + (r.h - 12.6) * 0.2}
                  stroke={style.text}
                  strokeWidth={0.2}
                  strokeDasharray="0.6 0.5"
                />
                <text
                  className="pack-gauge-text"
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 4.3}
                  textAnchor="middle"
                  fill={isSel || isActive ? "var(--accent)" : style.text}
                  fontSize={1.5}
                  letterSpacing={0.1}
                >
                  {level.capacityPct.toFixed(1)} % · {Math.round(level.capacityMah)} mAh
                </text>
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 1.9}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={1.2}
                  letterSpacing={0.1}
                >
                  pack {level.packsFitted} · dashed line 80 %
                </text>
              </g>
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
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        CHARGE IN: Dell's figures
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        PACK LEVEL: the twin's estimate
      </text>
    </svg>
    </MapFrame>
  );
}
