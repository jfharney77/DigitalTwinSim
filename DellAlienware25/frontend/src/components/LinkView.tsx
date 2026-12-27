import type { LinkAnatomy, LinkRegion, LinkState, RegionKind } from "../types";
import { gauge, scanSeconds, scanSpoken, scanText } from "../scan";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map: draws whatever regions and wires the backend sends, so the
// layout is data (anatomy.py), not code. The monitor's outline is derived from
// each region's `zone` field. A connector is drawn heavy only while both of
// its ends are lit, so the cable in use is the one that shows.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  monitor: "MONITOR",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["source", "videolink", "videoin", "controller", "scaler", "panel", "backlight", "peripheral", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const EDGE_COLOR: Record<string, string> = {
  all: "#c9a94f",
  video: "#7aa6d0",
  usb: "#a07ac9",
  power: "#c98a4f",
};

function connectors(anatomy: LinkAnatomy) {
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const out: { a: LinkRegion; b: LinkRegion; path: string }[] = [];
  for (const w of anatomy.wires ?? []) {
    const a = byId.get(w.a);
    const b = byId.get(w.b);
    if (a && b) out.push({ a, b, path: w.path });
  }
  return out;
}

// Join two boxes edge to edge along the horizontal axis, whichever is left.
function ends(a: LinkRegion, b: LinkRegion) {
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: LinkRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "monitor") continue;
    const b = boxes.get(r.zone);
    boxes.set(
      r.zone,
      b
        ? {
            x0: Math.min(b.x0, r.x),
            y0: Math.min(b.y0, r.y),
            x1: Math.max(b.x1, r.x + r.w),
            y1: Math.max(b.y1, r.y + r.h),
          }
        : { x0: r.x, y0: r.y, x1: r.x + r.w, y1: r.y + r.h },
    );
  }
  return [...boxes.entries()];
}

export function LinkView({
  anatomy,
  state,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: LinkAnatomy;
  // The trace state, for the gauge under the cable in use and the scan line
  // on the panel. Without it (the anatomy page) neither is drawn.
  state?: LinkState | null;
  active?: Set<string>;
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
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: LinkRegion) => r.x + MARGIN;
  const ry = (r: LinkRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} link map`}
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
      {zoneBoxes(anatomy.regions).map(([zone, b]) => (
        <g key={zone} className="zone-outline">
          <rect
            x={b.x0 + MARGIN - ZONE_PAD}
            y={b.y0 + MARGIN - ZONE_PAD}
            width={b.x1 - b.x0 + 2 * ZONE_PAD}
            height={b.y1 - b.y0 + 2 * ZONE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - ZONE_PAD + 0.6}
            y={b.y0 + MARGIN - ZONE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[zone] ?? zone.toUpperCase()}
          </text>
        </g>
      ))}
      {connectors(anatomy).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "dock-link dock-link-live" : "dock-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const label = r.label;
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const textFill = isSel || isActive ? "var(--accent)" : style.text;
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
                fill={textFill}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={textFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {label}
              </text>
            )}
          </g>
        );
      })}
      {(() => {
        // The pixel clock against the port's ceiling, under the cable in use.
        const g = state ? gauge(state) : null;
        const cable = g ? anatomy.regions.find((r) => r.id === g.cable) : null;
        if (!g || !cable) return null;
        const x = rx(cable);
        const y = ry(cable) + cable.h + 1.2;
        const look = regionLook?.(cable.id);
        return (
          <g className="clock-gauge" role="img" aria-label={g.spoken} opacity={look?.opacity ?? 1}>
            <rect x={x} y={y} width={cable.w} height={1.4} rx={0.4} fill="#111a28" stroke="#34465e" strokeWidth={0.15} />
            {g.fraction > 0 && (
              <rect
                className="clock-gauge-fill"
                x={x}
                y={y}
                width={cable.w * g.fraction}
                height={1.4}
                rx={0.4}
                fill={g.refused ? "#c98a4f" : "var(--accent)"}
              />
            )}
            <text className="clock-gauge-text" x={x + cable.w / 2} y={y + 3.4} textAnchor="middle" fill="#c5d1e0" fontSize={1.3}>
              {g.text}
            </text>
            {g.refused && (
              <text x={x + cable.w / 2} y={y + 5.2} textAnchor="middle" fill="#c98a4f" fontSize={1.3}>
                refused
              </text>
            )}
          </g>
        );
      })()}
      {(() => {
        // The panel is drawn top to bottom; the line's speed is the trace's
        // active scan time, slowed a thousand times (scan.ts).
        const panel = state ? anatomy.regions.find((r) => r.id === "panel") : null;
        if (!state || !panel) return null;
        const x = rx(panel) + 2;
        const y = ry(panel) + 4.4;
        const w = panel.w - 4;
        const h = panel.h - 9;
        const on = state.refreshHzDelivered > 0;
        const look = regionLook?.(panel.id);
        return (
          <g className="scan" role="img" aria-label={scanSpoken(state)} opacity={look?.opacity ?? 1} pointerEvents="none">
            <rect x={x} y={y} width={w} height={h} rx={0.4} fill="#0d1420" stroke="#34465e" strokeWidth={0.15} />
            <line x1={x} y1={y + h / 2} x2={x + w} y2={y + h / 2} stroke="#34465e" strokeWidth={0.12} strokeDasharray="0.6 0.5" />
            {on && (
              <rect
                // Remount when the mode changes so the sweep restarts at the top.
                key={`${state.refreshHzDelivered}-${state.input}`}
                className="scan-line"
                x={x}
                y={y - 0.18}
                width={w}
                height={0.36}
                fill="var(--accent)"
                style={{
                  animationDuration: `${scanSeconds(state.activeScanMs)}s`,
                  ["--scan-travel" as string]: `${h}px`,
                }}
              />
            )}
            <text className="scan-text" x={x + w / 2} y={y + h + 2.2} textAnchor="middle" fill="#c5d1e0" fontSize={1.3}>
              {scanText(state)}
            </text>
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        THE COMPUTER AND ITS CABLE
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE MONITOR — inputs, scaler, panel
      </text>
    </svg>
    </MapFrame>
  );
}
