import type { ClickState, MouseAnatomy, MouseRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  formatHours,
  formatMs,
  formatRate,
  joinBoxes,
  rulerSpan,
  waitStartX,
} from "../clickGeometry";

// Data-driven map: draws whatever regions and links the backend sends, so the
// layout is data (anatomy.py), not code. The mouse's outline is derived from
// each region's `zone` field. A link is drawn dashed and dim until both of
// its ends are lit, solid while both are lit, and as moving dashes while the
// press is moving along it at this step.
//
// The "interval" region is one report interval drawn to scale. On top of it
// the view draws a ruler from the trace: the report that just left on the
// left, the next one on the right, the average wait as the filled half and
// the worst wait as the whole width.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = [
  "input", "sensor", "soc", "radio", "battery", "dcin", "timing", "wireless",
  "cable", "host",
];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_COLOR: Record<string, string> = {
  signal: "#8f8fe0",
  radio: "#6fb7c9",
  usb: "#6fb7c9",
  power: "#c9a94f",
  charge: "#c9a94f",
};

function zoneBox(regions: MouseRegion[], zone: string) {
  const rs = regions.filter((r) => r.zone === zone);
  if (rs.length === 0) return null;
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function MouseView({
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
  anatomy: MouseAnatomy;
  active?: Set<string>;
  // Region ids the press is moving through at this step (a subset of active).
  flow?: Set<string>;
  // The trace step to draw the report interval from; omit for a bare map.
  state?: ClickState | null;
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
  const rx = (r: MouseRegion) => r.x + MARGIN;
  const ry = (r: MouseRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const mouse = zoneBox(anatomy.regions, "mouse");

  const bar = byId.get("interval");
  const ruler = state && bar ? rulerSpan(bar) : null;
  const barLook = regionLook?.("interval");
  // The press has reached the report clock from the press step on.
  const waiting = !!state && state.phase !== "idle";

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
      {mouse && (
        <g className="zone-outline">
          <rect
            x={mouse.x0 + MARGIN - ZONE_PAD}
            y={mouse.y0 + MARGIN - ZONE_PAD}
            width={mouse.x1 - mouse.x0 + 2 * ZONE_PAD}
            height={mouse.y1 - mouse.y0 + 2 * ZONE_PAD}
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
        // Moving dashes come from twin-ui's motion.css.
        return flowing ? (
          <g key={`${a.id}-${b.id}`} className="flow-fast">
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
      {state && bar && ruler && (
        <g
          className="mouse-interval"
          role="img"
          aria-label={
            `One report interval at ${formatRate(state.rateHz)}: ${formatMs(state.intervalMs)} between two reports. ` +
            `A press waits ${formatMs(state.waitMs)} on average, half the interval, ` +
            `and ${formatMs(state.worstWaitMs)} at worst, the whole interval.`
          }
          pointerEvents="none"
          opacity={barLook ? barLook.opacity : 1}
        >
          <line
            x1={ruler.x0 + MARGIN}
            x2={ruler.x1 + MARGIN}
            y1={ruler.y + MARGIN}
            y2={ruler.y + MARGIN}
            stroke="#8494aa"
            strokeWidth={0.3}
          />
          {waiting && (
            <rect
              className="mouse-interval-average"
              x={waitStartX(bar, state.waitMs, state.intervalMs) + MARGIN}
              y={ruler.y + MARGIN - 0.55}
              width={ruler.x1 - waitStartX(bar, state.waitMs, state.intervalMs)}
              height={1.1}
              fill="var(--accent)"
              opacity={0.55}
            />
          )}
          {[ruler.x0, ruler.x1].map((x) => (
            <line
              key={x}
              x1={x + MARGIN}
              x2={x + MARGIN}
              y1={ruler.y + MARGIN - 1.1}
              y2={ruler.y + MARGIN + 1.1}
              stroke="#ffffff"
              strokeWidth={0.35}
            />
          ))}
          <line
            className="mouse-interval-mid"
            x1={waitStartX(bar, state.waitMs, state.intervalMs) + MARGIN}
            x2={waitStartX(bar, state.waitMs, state.intervalMs) + MARGIN}
            y1={ruler.y + MARGIN - 0.9}
            y2={ruler.y + MARGIN + 0.9}
            stroke="var(--accent)"
            strokeWidth={0.35}
          />
          <text x={ruler.x0 + MARGIN} y={ruler.y + MARGIN + 2.6} fill="#ffffff" fontSize={1.25}>
            just missed: {formatMs(state.worstWaitMs)}
          </text>
          <text
            className="mouse-interval-avg-label"
            x={(ruler.x0 + ruler.x1) / 2 + MARGIN}
            y={ruler.y + MARGIN + 2.6}
            textAnchor="middle"
            fill="#ffffff"
            fontSize={1.25}
          >
            average: {formatMs(state.waitMs)}
          </text>
          <text
            x={ruler.x1 + MARGIN}
            y={ruler.y + MARGIN + 2.6}
            textAnchor="end"
            fill="#ffffff"
            fontSize={1.25}
          >
            next report
          </text>
        </g>
      )}
      {state && !tourCamera && (
        <>
          <text className="mouse-caption" x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7}>
            {formatRate(state.rateHz)} {state.link}, one report every {formatMs(state.intervalMs)}
          </text>
          <text
            className="mouse-caption"
            x={W - MARGIN}
            y={H + 2.6}
            textAnchor="end"
            fill="#8494aa"
            fontSize={1.7}
          >
            {state.link === "wired"
              ? "powered by the cable"
              : `${formatHours(state.runtimeH, state.runtimeSource === "estimate")} on a charge (${
                  state.runtimeSource === "dell" ? "Dell" : "estimate"
                })`}
          </text>
        </>
      )}
    </svg>
    </MapFrame>
  );
}
