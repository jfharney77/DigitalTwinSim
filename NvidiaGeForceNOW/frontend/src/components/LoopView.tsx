import type { StackAnatomy, StackRegion, RegionKind } from "../types";
import { RING_MARGIN, ringCaption, queueCaption } from "../ringArcs";
import type { LedgerState } from "../ringArcs";
import { LateTally, TimeRing } from "./TimeRing";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Zone outlines are derived from
// each region's `zone` field: the device, the network and the rig are drawn
// around whatever regions claim them. The `active` set lights regions up
// during playback, and the two arrows are derived from it: the input arrow is
// drawn on the uplink while it is lit and the frames arrow on the downlink
// while it is lit, so the loop's direction is visible exactly when something
// is crossing. A region of kind `ghost` is drawn dashed and hollow: it marks
// where a gaming GPU would be, and nothing is there.
//
// Given a step's ledger (`state`, with `ringScaleUs`), the map also draws the
// click's lap round itself: a ring whose arcs are the stages' microseconds
// (components/TimeRing.tsx, arithmetic in ../ringArcs.ts). The map's margin
// grows to hold four laps; without `state` the drawing is exactly as before.

const PLAIN_MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  device: "ON THE DEVICE",
  network: "THE NETWORK \u2014 CROSSED TWICE",
  cloud: "NVIDIA DATA CENTER \u2014 ONE RIG",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["display", "decoder", "ghost", "input", "downlink", "uplink", "edge", "encoder", "gpu", "facility", "game", "storage"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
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

export function LoopView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  state,
  ringScaleUs,
  slackUs,
  ringRegions,
}: {
  anatomy: StackAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, in the same coordinates (the compare view's
  // outlines round the parts that differ).
  overlay?: React.ReactNode;
  // The two orientation captions under the map. The compare view passes the
  // other machine's.
  captions?: string[];
  // The click's lap: this step's ledger, the µs that one lap stands for
  // (ringScale(trace)), and the slack the queue's wait is measured against.
  state?: LedgerState | null;
  ringScaleUs?: number;
  slackUs?: number;
  // A stage's region under another id (the local PC renders on "gpu-space").
  ringRegions?: Record<string, string>;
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
  const ring = state && ringScaleUs && ringScaleUs > 0 ? { state, scaleUs: ringScaleUs } : null;
  // The outline padding; wider when the ring is drawn round the regions.
  const MARGIN = ring ? RING_MARGIN : PLAIN_MARGIN;
  // Lines under the map: the orientation captions, then the ring's two.
  const FOOT = ring ? 9 : 4;
  const ringText = ring ? ringCaption(ring.state, ring.scaleUs) : "";
  const queueText = ring ? queueCaption(ring.state, slackUs ?? 0) : "";
  const displayRegion = anatomy.regions.find((r) => r.id === "display");
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: StackRegion) => r.x + MARGIN;
  const ry = (r: StackRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + FOOT) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + FOOT}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: the device, the two directions of the network and one rig in an NVIDIA data center${
        ring ? `. Time ring: ${ringText}${queueText ? `. ${queueText}` : ""}` : ""
      }`}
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
      {tileBoxes(anatomy.regions).map(([tile, b]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - TILE_PAD}
            y={b.y0 + MARGIN - TILE_PAD}
            width={b.x1 - b.x0 + 2 * TILE_PAD}
            height={b.y1 - b.y0 + 2 * TILE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - TILE_PAD + 0.6}
            y={b.y0 + MARGIN - TILE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
      {ring && (
        <TimeRing
          regions={anatomy.regions}
          offset={MARGIN}
          state={ring.state}
          scaleUs={ring.scaleUs}
          slackUs={slackUs ?? 0}
          regionFor={ringRegions}
          colourOf={(r) => KIND_STYLE[r.kind].stroke}
        />
      )}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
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
              strokeDasharray={r.kind === "ghost" ? "1.2 0.9" : undefined}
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
      {(() => {
        const up = anatomy.regions.find((r) => r.kind === "uplink");
        const down = anatomy.regions.find((r) => r.kind === "downlink");
        const arrows = [];
        if (up && active?.has(up.id)) {
          const y = up.y + MARGIN + up.h * 0.78;
          const x0 = up.x + MARGIN + 2;
          const x1 = up.x + up.w + MARGIN - 2;
          arrows.push(
            <g key="up">
              <line x1={x0} y1={y} x2={x1 - 1} y2={y} stroke="var(--accent)" strokeWidth={0.25} strokeDasharray="0.8 0.8" />
              <path d={`M ${x1} ${y} l -1.4 -0.8 v 1.6 z`} fill="var(--accent)" />
            </g>,
          );
        }
        if (down && active?.has(down.id)) {
          const y = down.y + MARGIN + down.h * 0.6;
          const x0 = down.x + MARGIN + 2;
          const x1 = down.x + down.w + MARGIN - 2;
          arrows.push(
            <g key="down">
              <line x1={x0 + 1} y1={y} x2={x1} y2={y} stroke="var(--accent)" strokeWidth={0.9} />
              <path d={`M ${x0} ${y} l 2 -1.3 v 2.6 z`} fill="var(--accent)" />
              <text x={(x0 + x1) / 2} y={y + 3} textAnchor="middle" fill="var(--accent)" fontSize={1.3} letterSpacing={0.15}>
                megabits of video
              </text>
            </g>,
          );
        }
        if (arrows.length === 0) return null;
        return (
          <g className="link-flow" pointerEvents="none">
            {arrows}
          </g>
        );
      })()}
      {ring && displayRegion && (
        <LateTally
          region={displayRegion}
          offset={MARGIN}
          state={ring.state}
          textColour={KIND_STYLE[displayRegion.kind].text}
        />
      )}
      {overlay}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "LEFT — the device: click out, photon back"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "RIGHT — the rig: game, GPU, encoder"}
      </text>
      {ring && (
        <text className="ring-caption" x={W / 2} y={H + 5.4} textAnchor="middle" fill="#c8d3e2" fontSize={1.6} letterSpacing={0.15}>
          {ringText}
        </text>
      )}
      {ring && queueText && (
        <text className="ring-queue-caption" x={W / 2} y={H + 7.8} textAnchor="middle" fill="#c8d3e2" fontSize={1.6} letterSpacing={0.15}>
          {queueText}
        </text>
      )}
    </svg>
    </MapFrame>
  );
}
