import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

import { channelLanes, laneSummary } from "../channelLanes";
import type { LaneStep } from "../channelLanes";

// DCI-366: the memory channels as lanes. The trace page passes this; the
// tour, the upgrade planner and the anatomy page do not, and draw as before.
export interface LaneLayer {
  step: LaneStep;
  // The fastest bus speed in the trace, MT/s: the full-width lane.
  referenceMts: number;
}
const LANE_FULL = 1.6; // width of a lane at the reference speed, map units
const LANE_FAST = "#6cc0f5";
const LANE_SLOWED = "#8fa1b8";

// How the upgrade planner draws a slot: a kept module solid, a kept module
// that changes slot solid with a dashed edge, a bought one outlined only.
export type SlotLook = "kept" | "moved" | "new";
const SOLID = "#6cc0f5";
const ON_SOLID = "#06101c";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code. The `active` set lights
// regions during playback: on the trace page those are the slots holding a
// DIMM. Each slot carries a small tab mark, light for the white-tab slot of a
// channel (kind "dimm") and dark for the black-tab slot (kind "mem"), so the
// two slots of a pair can be told apart without colour.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["dimm", "mem", "cpu", "riser", "storage", "boot", "network", "management", "cooling", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  slotLook,
  lanes,
}: {
  anatomy: ServerAnatomy;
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
  slotLook?: (id: string) => SlotLook | undefined;
  lanes?: LaneLayer;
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
  const rx = (r: ServerRegion) => r.x + MARGIN;
  const ry = (r: ServerRegion) => r.y + MARGIN;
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
        const slot = slotLook?.(r.id);
        const solid = slot === "kept" || slot === "moved";
        const labelFill = solid
          ? ON_SOLID
          : slot === "new"
            ? SOLID
            : isSel || isActive
              ? "var(--accent)"
              : style.text;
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
              fill={
                solid ? SOLID : slot === "new" ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill
              }
              stroke={slot === "moved" ? "#ffffff" : slot ? SOLID : stroke}
              strokeWidth={slot ? 0.6 : isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={slot === "moved" ? "1.2 0.8" : undefined}
            />
            {(r.kind === "dimm" || r.kind === "mem") && (
              <rect
                x={rx(r) + 0.5}
                y={ry(r) + 0.6}
                width={r.w - 1}
                height={1.1}
                rx={0.3}
                fill={r.kind === "dimm" ? "#e8eef5" : "#05080d"}
                stroke="#8fa1b8"
                strokeWidth={0.15}
              />
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={labelFill}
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
                fill={labelFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {lanes &&
        (() => {
          const drawn = channelLanes(
            anatomy.channels ?? [],
            anatomy.regions,
            anatomy.processorRegionId,
            lanes.step,
            lanes.referenceMts,
          );
          return (
            <g
              className="lane-layer"
              role="img"
              aria-label={laneSummary(drawn, lanes.step).join(" ")}
              pointerEvents="none"
              fill="none"
            >
              {drawn.map((l) => {
                const x1 = l.x1 + MARGIN;
                const x2 = l.x2 + MARGIN;
                const y = l.y1 + MARGIN;
                const width = LANE_FULL * l.share;
                const ink = l.slowed ? LANE_SLOWED : LANE_FAST;
                return (
                  <g
                    key={l.channel}
                    className="lane"
                    data-channel={l.channel}
                    data-gbps={l.gbps.toFixed(1)}
                    data-empty={l.empty || undefined}
                    data-doubled={l.doubled || undefined}
                  >
                    {l.empty ? (
                      <>
                        <line x1={x1} y1={y} x2={x2} y2={y} stroke={LANE_SLOWED} strokeWidth={0.2} strokeDasharray="0.8 0.8" opacity={0.7} />
                        <circle cx={x2} cy={y} r={0.5} stroke={LANE_SLOWED} strokeWidth={0.2} opacity={0.7} />
                      </>
                    ) : (
                      <>
                        <line x1={x1} y1={y} x2={x2} y2={y} stroke="var(--die)" strokeWidth={width + 0.5} strokeLinecap="round" />
                        <line x1={x1} y1={y} x2={x2} y2={y} stroke={ink} strokeWidth={width} strokeLinecap="round" />
                        <circle cx={x2} cy={y} r={0.5 + width / 2} fill={ink} stroke="var(--die)" strokeWidth={0.25} />
                      </>
                    )}
                    {l.doubled && (
                      <circle className="lane-ring" cx={x2} cy={y} r={2.1} stroke="var(--core-hot)" strokeWidth={0.45} />
                    )}
                  </g>
                );
              })}
            </g>
          );
        })()}
      {/* Orientation: the rear is drawn at the top; a pair of slots is a channel. */}
      <text x={MARGIN} y={H + 2.6} fill="#8fa1b8" fontSize={1.7} letterSpacing={0.3}>
        TOP: the rear of the chassis
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8fa1b8"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        Each pair of slots is one memory channel
      </text>
    </svg>
    </MapFrame>
  );
}
