import type { DeskState, KmAnatomy, KmRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { formatMonths, formatPct, joinBoxes, levelBox } from "../life";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. Each device's outline is derived
// from its regions' `zone` field. A link is drawn dashed and dim until both
// of its ends are lit, solid while both are lit, and as moving dashes while
// charge is flowing along it at this step.
//
// On top of each device's cells the view draws the charge left in them from
// the trace: a level that falls as the months go by.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "battery", "dcdc", "input", "sensor", "controller", "radio", "peripheral", "client",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  power: "#c9a94f",
  radio: "#6fb7c9",
  usb: "#8f8fe0",
};

const ZONES: { zone: string; caption: string }[] = [
  { zone: "keyboard", caption: "Keyboard: its life is set by hours awake" },
  { zone: "mouse", caption: "Mouse: its life is set by time moving" },
];

function zoneBox(regions: KmRegion[], zone: string) {
  const rs = regions.filter((r) => r.zone === zone);
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function DeskView({
  anatomy,
  active,
  flow,
  state,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: KmAnatomy;
  active?: Set<string>;
  // Region ids charge is moving through at this step (a subset of active).
  flow?: Set<string>;
  // The trace step to draw the cells' levels from; omit for a bare map.
  state?: DeskState | null;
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
  const rx = (r: KmRegion) => r.x + MARGIN;
  const ry = (r: KmRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const levels = state
    ? [
        {
          id: "kb-cells",
          name: "Keyboard cells",
          pct: state.kbRemainingPct,
          monthsLeft: state.kbMonthsLeft,
          spent: state.kbMode === "spent",
          note: "",
        },
        {
          id: "mouse-cell",
          name: "Mouse cell",
          pct: state.mouseRemainingPct,
          monthsLeft: state.mouseMonthsLeft,
          spent: state.mouseMode === "spent" || state.mouseCellNumber > 1,
          note: state.mouseCellNumber > 1 ? "first AA; a second is fitted" : "",
        },
      ]
    : [];

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} map`}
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
      {ZONES.map(({ zone, caption }) => {
        const box = zoneBox(anatomy.regions, zone);
        if (!box) return null;
        return (
          <g key={zone} className="zone-outline">
            <rect
              x={box.x0 + MARGIN - ZONE_PAD}
              y={box.y0 + MARGIN - ZONE_PAD}
              width={box.x1 - box.x0 + 2 * ZONE_PAD}
              height={box.y1 - box.y0 + 2 * ZONE_PAD}
              rx={1.2}
              fill="#111a28"
              stroke="#34465e"
              strokeWidth={0.3}
              strokeDasharray="1 0.6"
            />
            <text
              className="desk-zone-caption"
              x={box.x0 + MARGIN - ZONE_PAD}
              y={box.y1 + MARGIN + ZONE_PAD + 2.3}
              fill="#a9b6c8"
              fontSize={1.7}
            >
              {caption}
            </text>
          </g>
        );
      })}
      {anatomy.links.map((link) => {
        const a = byId.get(link.a);
        const b = byId.get(link.b);
        if (!a || !b) return null;
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const flowing = (flow?.has(a.id) ?? false) && (flow?.has(b.id) ?? false);
        const p = joinBoxes(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        const line = (
          <line
            className={flowing ? "km-link km-link-flow" : live ? "km-link km-link-live" : "km-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={flowing ? "var(--accent)" : live ? LINK_COLOR[link.kind] ?? "#8f8fe0" : "#2a3648"}
            strokeWidth={flowing ? 0.6 : live ? 0.35 : 0.2}
            strokeDasharray={flowing ? "1.2 0.6" : live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
        // Moving dashes come from twin-ui's motion.css. Charge leaves these
        // cells in microamps, so the dashes are the slow kind.
        return flowing ? (
          <g key={`${a.id}-${b.id}`} className="flow-slow">
            {line}
          </g>
        ) : (
          <g key={`${a.id}-${b.id}`}>{line}</g>
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const len = r.label.length || 1;
        const fontSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && fontSize >= 0.9;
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
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 9 ? r.h / 2 + fontSize * 0.35 : 2.8)}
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
      {levels.map((lv) => {
        const cell = byId.get(lv.id);
        if (!cell) return null;
        // The level sits under the label, in the lower part of the block.
        const well = { x: cell.x, y: cell.y + 3.6, w: cell.w, h: cell.h - 3.6 };
        const fill = levelBox(lv.pct, well);
        const look = regionLook?.(lv.id);
        return (
          <g
            key={lv.id}
            className="km-level"
            role="img"
            aria-label={
              lv.spent
                ? `${lv.name}: spent${lv.note ? ` (${lv.note})` : ""}.`
                : `${lv.name}: ${formatPct(lv.pct)} of the charge left, ` +
                  `${formatMonths(lv.monthsLeft)} at this week's rate. The twin's estimate.`
            }
            pointerEvents="none"
            opacity={look ? look.opacity : 1}
          >
            {fill.h > 0 && (
              <rect
                className="km-level-fill"
                x={fill.x + MARGIN}
                y={fill.y + MARGIN}
                width={fill.w}
                height={fill.h}
                fill="var(--accent)"
                opacity={0.2}
              />
            )}
            {fill.h > 0 && (
              <line
                className="km-level-line"
                x1={fill.x + MARGIN}
                x2={fill.x + fill.w + MARGIN}
                y1={fill.y + MARGIN}
                y2={fill.y + MARGIN}
                stroke="var(--accent)"
                strokeWidth={0.35}
              />
            )}
            <text
              className="km-level-pct"
              x={rx(cell) + cell.w / 2}
              y={ry(cell) + 9.6}
              textAnchor="middle"
              fill="#ffffff"
              fontSize={2.5}
            >
              {lv.spent ? "spent" : formatPct(lv.pct)}
            </text>
            <text
              x={rx(cell) + cell.w / 2}
              y={ry(cell) + 12.4}
              textAnchor="middle"
              fill="#ffffff"
              fontSize={1.35}
            >
              {lv.spent ? lv.note || "0 mAh left" : "of the charge left"}
            </text>
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7}>
        Dell: up to 36 months for the pair
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
        Charge levels: the twin's estimates
      </text>
    </svg>
    </MapFrame>
  );
}
