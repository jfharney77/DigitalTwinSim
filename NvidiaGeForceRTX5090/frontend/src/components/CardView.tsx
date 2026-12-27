import type { CardAnatomy, CardRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven power-map renderer: draws whatever regions the backend sends,
// so the card is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback, and
// `load` draws the limit inside the cable: a bar whose filled share is the
// connector's draw over the limit in force, so headroom is the part left dark.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["supply", "board", "cable", "powerpin", "sense", "slot", "merge", "controller", "vrm", "gpu", "memory", "rest", "cooling"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// One 12 V pin's current, ready to draw (built in App from pinGlyphs.ts).
export interface PinMark {
  fraction: number; // amps over the bar scale, 0..1
  ratingFraction: number;
  over: boolean;
  hot: number; // 0..1, towards the error colour
  strength: number; // 0..1, opacity
  label: string;
}

export function CardView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  load,
  pinMarks,
}: {
  anatomy: CardAnatomy;
  active?: Set<string>;
  // Failure scenarios: regions that are down or refused at this step.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Connector draw over the limit in force, 0..1. Drawn as a bar in the cable.
  load?: number;
  // Per-pin current at full load (PinCurrentPanel): a wire from each 12 V
  // pin to the cable, coloured by its heating, and a bar along the foot of
  // the pin with a tick at the rating. Absent, the map draws as before.
  pinMarks?: PinMark[];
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
  const rx = (r: CardRegion) => r.x + MARGIN;
  const ry = (r: CardRegion) => r.y + MARGIN;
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
        const isFailed = failed?.has(r.id) ?? false;
        const isActive = !isFailed && (active?.has(r.id) ?? false);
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
            className={
              isFailed
                ? "an-region region-failed"
                : isActive
                  ? "an-region region-active"
                  : "an-region"
            }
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
      {load !== undefined && budgetBar(anatomy, load)}
      {pinMarks && pinMarks.length > 0 && pinCurrentMarks(anatomy, pinMarks)}
      {/* Orientation: consumers on top, the supply they stand on below. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ABOVE — the card: where the power is spent
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BELOW — the slot and the one connector that feed it
      </text>
    </svg>
    </MapFrame>
  );
}

// The limit, drawn where it lives: a track along the bottom of the cable
// whose filled share is the connector's draw over the limit the sense pins
// state. Derived from the region kind, so a redrawn map keeps the bar.
function budgetBar(anatomy: CardAnatomy, load: number) {
  const cable = anatomy.regions.find((r) => r.kind === "cable");
  if (!cable) return null;
  const x = cable.x + MARGIN + 1.2;
  const w = cable.w - 2.4;
  const y = cable.y + MARGIN + cable.h - 1.1;
  const share = Math.max(0, Math.min(1, load));
  return (
    <g className="budget-bar" pointerEvents="none">
      <rect x={x} y={y} width={w} height={0.7} rx={0.3} fill="#0a181c" stroke="#2e5666" strokeWidth={0.12} />
      <rect x={x} y={y} width={w * share} height={0.7} rx={0.3} fill="var(--accent)" />
    </g>
  );
}

// Each pin's current where the pin is: a wire down to the cable whose colour
// is its heating, and a bar at the pin's foot with a tick at the rating. The
// group has one accessible name; the per-pin figures are in the panel.
function pinCurrentMarks(anatomy: CardAnatomy, marks: PinMark[]) {
  const pins = anatomy.regions.filter((r) => r.kind === "powerpin");
  const cable = anatomy.regions.find((r) => r.kind === "cable");
  if (!cable || pins.length !== marks.length) return null;
  return (
    <g className="pin-marks" pointerEvents="none" role="img" aria-label={marks.map((m) => m.label).join("; ")}>
      {pins.map((p, i) => {
        const m = marks[i];
        const cx = p.x + MARGIN + p.w / 2;
        const bx = p.x + MARGIN + 0.7;
        const bw = p.w - 1.4;
        const by = p.y + MARGIN + p.h - 1.0;
        const colour = `color-mix(in srgb, var(--dell-error) ${Math.round(m.hot * 100)}%, #8494aa)`;
        return (
          <g key={p.id}>
            <line
              x1={cx}
              x2={cx}
              y1={p.y + MARGIN + p.h}
              y2={cable.y + MARGIN}
              stroke={colour}
              strokeWidth={1.1}
              opacity={m.strength}
            />
            <rect x={bx} y={by} width={bw} height={0.55} rx={0.2} fill="#0a181c" stroke="#2e5666" strokeWidth={0.1} />
            <rect
              x={bx}
              y={by}
              width={bw * m.fraction}
              height={0.55}
              rx={0.2}
              fill={m.over ? "var(--dell-error)" : "var(--accent)"}
            />
            <line
              x1={bx + bw * m.ratingFraction}
              x2={bx + bw * m.ratingFraction}
              y1={by - 0.3}
              y2={by + 0.85}
              stroke="#ffffff"
              strokeWidth={0.15}
            />
          </g>
        );
      })}
    </g>
  );
}
