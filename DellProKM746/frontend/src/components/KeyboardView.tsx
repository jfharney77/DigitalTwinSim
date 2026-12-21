import type { CellState, KmAnatomy, KmRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { formatJoules, formatVolts, joinBoxes, levelBands, levelY } from "../cellGeometry";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. The keyboard's outline is derived
// from each region's `zone` field. A link is drawn dashed and dim until both
// of its ends are lit, solid while both are lit, and as moving dashes while
// energy is flowing along it at this step.
//
// The cell is the two "store" regions, stacked on one voltage scale. On top of
// them the view draws the cell's level from the trace: how full it is, and on
// which side of the cut-off line the charge sits.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "adapter", "dcin", "charger", "store", "loss", "dcdc", "input", "soc",
  "radio", "client", "peripheral",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  charge: "#c9a94f",
  discharge: "#c9a94f",
  power: "#c9a94f",
  leak: "#c97a6a",
  radio: "#6fb7c9",
};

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

export function KeyboardView({
  anatomy,
  active,
  flow,
  state,
  vMax,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: KmAnatomy;
  active?: Set<string>;
  // Region ids energy is moving through at this step (a subset of active).
  flow?: Set<string>;
  // The trace step to draw the cell's level from; omit for a bare map.
  state?: CellState | null;
  // Full-charge voltage, which sets the level's scale.
  vMax?: number;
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
  const keyboard = zoneBox(anatomy.regions, "keyboard");

  const top = byId.get("cell");
  const floor = byId.get("cell-floor");
  const showLevel = !!state && !!vMax && !!top && !!floor;
  const bands = showLevel ? levelBands(state.cellV, vMax, top, floor) : null;
  const cellLook = regionLook?.("cell");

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
      {keyboard && (
        <g className="zone-outline">
          <rect
            x={keyboard.x0 + MARGIN - ZONE_PAD}
            y={keyboard.y0 + MARGIN - ZONE_PAD}
            width={keyboard.x1 - keyboard.x0 + 2 * ZONE_PAD}
            height={keyboard.y1 - keyboard.y0 + 2 * ZONE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
        </g>
      )}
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
        // Moving dashes come from twin-ui's motion.css; a charge runs faster
        // than the trickle out to the keys.
        return flowing ? (
          <g key={`${a.id}-${b.id}`} className={link.kind === "charge" ? "flow-fast" : "flow-slow"}>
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
                y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
      {showLevel && bands && (
        <g
          className="km-level"
          role="img"
          aria-label={
            `Cell at ${formatVolts(state.cellV)} of ${formatVolts(vMax)}: ` +
            `${formatJoules(state.usableJ)} usable above the cut-off, ` +
            `${formatJoules(state.belowCutoffJ)} below it.`
          }
          pointerEvents="none"
          opacity={cellLook ? cellLook.opacity : 1}
        >
          {bands.usable.h > 0 && (
            <rect
              className="km-level-usable"
              x={rx(top) + 0.5}
              y={bands.usable.y + MARGIN}
              width={top.w - 1}
              height={bands.usable.h}
              fill="var(--accent)"
              opacity={0.18}
            />
          )}
          {bands.below.h > 0 && (
            <rect
              className="km-level-below"
              x={rx(floor) + 0.5}
              y={bands.below.y + MARGIN}
              width={floor.w - 1}
              height={bands.below.h}
              fill="#8494aa"
              opacity={0.2}
            />
          )}
          <line
            className="km-level-line"
            x1={rx(top) - 0.8}
            x2={rx(top) + top.w + 0.8}
            y1={levelY(state.cellV, vMax, top, floor) + MARGIN}
            y2={levelY(state.cellV, vMax, top, floor) + MARGIN}
            stroke="var(--accent)"
            strokeWidth={0.35}
          />
          <text
            className="km-level-volts"
            x={rx(top) + top.w / 2}
            y={ry(top) + 7.6}
            textAnchor="middle"
            fill="#ffffff"
            fontSize={2.5}
          >
            {formatVolts(state.cellV)}
          </text>
          <text
            x={rx(top) + top.w / 2}
            y={ry(top) + 10.4}
            textAnchor="middle"
            fill="#ffffff"
            fontSize={1.35}
          >
            {formatJoules(state.usableJ)} usable
          </text>
          <text
            x={rx(floor) + floor.w / 2}
            y={ry(floor) + 5.6}
            textAnchor="middle"
            fill="#ffffff"
            fontSize={1.35}
          >
            {formatJoules(state.belowCutoffJ)} unreachable
          </text>
        </g>
      )}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        CHARGE IN: seconds
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ENERGY OUT: months
      </text>
    </svg>
    </MapFrame>
  );
}
