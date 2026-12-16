import { useEffect, useState } from "react";
import { AuthorityLedger, BAND } from "./AuthorityLedger";
import { DRIFT_BAND, DriftStrip } from "./DriftStrip";
import type { Drift } from "./DriftStrip";
import type {
  ChannelState,
  DriveState,
  RegionKind,
  VehicleAnatomy,
  VehicleRegion,
} from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven architecture map: draws whatever regions the backend sends, so
// a different architecture is data (anatomy.py), not code. The `active` set
// lights regions during playback. The two channel lanes are derived from the
// region ids (the `-a` / `-b` suffix), never hard-coded, and each lane
// carries its own state tag from `channelStates`. A faulted channel's lane is
// outlined dashed in the error colour, and each failed region is drawn
// dashed in the same colour, distinct from an active one.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["camera", "radar", "lidar", "ultrasonic", "feed", "compute", "software", "link", "crosscheck", "vehicle"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const CHANNEL_TAG: Record<ChannelState, string> = {
  off: "off",
  selftest: "self-test",
  standby: "ready, computing unused",
  driving: "IN AUTHORITY",
  faulted: "FAULT",
};

// A phone-width window, where the ledger's ribbon keeps its last few chapters.
function useNarrow(): boolean {
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const query = window.matchMedia("(max-width: 640px)");
    const update = () => setNarrow(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  return narrow;
}

const ERROR = "#e0685a";
// The same red, lifted for text on a region's fill (5.5:1 there; the line
// colour was 3.7:1) (DCI-035).
const ERROR_TEXT = "#ff8f80";

function channelOf(id: string): string | null {
  const m = id.match(/-([ab])$/);
  return m ? m[1] : null;
}

interface Lane {
  channel: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

function lanesOf(regions: VehicleRegion[]): Lane[] {
  const by = new Map<string, VehicleRegion[]>();
  for (const r of regions) {
    const c = channelOf(r.id);
    if (c === null) continue;
    by.set(c, [...(by.get(c) ?? []), r]);
  }
  return [...by.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .map(([channel, rs]) => {
      const x0 = Math.min(...rs.map((r) => r.x));
      const y0 = Math.min(...rs.map((r) => r.y));
      const x1 = Math.max(...rs.map((r) => r.x + r.w));
      const y1 = Math.max(...rs.map((r) => r.y + r.h));
      return { channel, x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    });
}

export function VehicleView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  channelStates,
  ledger,
  drift,
  setAside,
}: {
  anatomy: VehicleAnatomy;
  // What each channel is doing, A first; omit on pages with no trace.
  channelStates?: ChannelState[];
  active?: Set<string>;
  // Regions the trace has failed; drawn dashed in the error colour.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace and the cursor: draws the authority ledger in a band under the
  // map. Without it (and in the tour) the map draws exactly as before.
  ledger?: { trace: DriveState[]; cursor: number };
  // The silent-wrong-answer scenario only: the drift against the lane edge,
  // under the ledger.
  drift?: Drift;
  // Both channels running and neither obeyed (the no-rule wrong answer).
  setAside?: boolean;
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
  const rx = (r: { x: number }) => r.x + MARGIN;
  const ry = (r: { y: number }) => r.y + MARGIN;
  const narrow = useNarrow();
  const lanes = lanesOf(anatomy.regions);
  const stateOf = (channel: string): ChannelState | undefined =>
    channelStates?.[channel === "a" ? 0 : 1];
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  // With the ledger the box is taller, at rest and zoomed alike, so the map
  // does not change height when the reader zooms.
  const below = (ledger ? BAND : 0) + (drift ? DRIFT_BAND : 0);
  const grow = (H + 4 + below) / (H + 4);
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        (camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)) * grow
      }`
    : `0 0 ${W} ${H + 4 + below}`;
  const laneB = lanes.find((l) => l.channel === "b");

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: logical map. Four sensor groups on the left reach two identical control channels, each with its own power feed, computer, software and command path to the vehicle's steering and brakes on the right.${
        channelStates
          ? " Channels: " +
            channelStates
              .map((p, i) => `channel ${i === 0 ? "A" : "B"} ${setAside ? "set aside" : CHANNEL_TAG[p].toLowerCase()}`)
              .join(", ") +
            "."
          : ""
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
      {/* One band per channel, under everything: a lane is everything that
          channel needs in order to hold authority. */}
      <g pointerEvents="none">
        {lanes.map((l) => {
          const bad = stateOf(l.channel) === "faulted";
          return (
            <g key={l.channel} className="channel-lane">
              <rect
                x={rx(l) - 0.8}
                y={ry(l) - 0.6}
                width={l.w + 1.6}
                height={l.h + 1.2}
                rx={1}
                fill="#111a28"
                stroke={bad ? ERROR : "#243246"}
                strokeWidth={bad ? 0.35 : 0.2}
                strokeDasharray={bad ? "1.2 0.8" : undefined}
              />
            </g>
          );
        })}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const isFailed = failed?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // The vehicle's own actuators are not part of Hyperion: always dashed.
        const foreign = r.kind === "vehicle";
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.55, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 2 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? ERROR
          : isSel || isActive
            ? "var(--accent)"
            : style.stroke;
        const textFill = isFailed
          ? ERROR_TEXT
          : isSel || isActive
            ? "var(--accent)"
            : style.text;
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
              strokeWidth={isSel || isActive || isFailed ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1 0.7" : foreign ? "1.6 0.8" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + vSize * 0.35}
                textAnchor="middle"
                fill={textFill}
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
                fill={textFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {/* Each channel's own state, written in its own lane under its computer. */}
      {channelStates && (
        <g pointerEvents="none" className="channel-tags">
          {lanes.map((l) => {
            const p = stateOf(l.channel);
            if (!p) return null;
            const thor = anatomy.regions.find((r) => r.id === `thor-${l.channel}`);
            const tx = thor ? rx(thor) + thor.w / 2 : rx(l) + l.w / 2;
            return (
              <text
                key={l.channel}
                x={tx}
                y={ry(l) + l.h - 2.2}
                textAnchor="middle"
                fontSize={1.7}
                letterSpacing={0.2}
                fill={
                  p === "faulted"
                    ? ERROR
                    : p === "driving"
                      ? "var(--accent)"
                      : "#7d8ea6"
                }
                // A dark halo under the glyphs: the tag sits on whatever the
                // lane is painted, lit or not (DCI-035).
                stroke="#0d1420"
                strokeWidth={0.5}
                strokeLinejoin="round"
                paintOrder="stroke"
              >
                {setAside ? "set aside" : CHANNEL_TAG[p]}
              </text>
            );
          })}
        </g>
      )}
      {/* Orientation: a logical map, the road at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SENSING: both computers see the road
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        THE VEHICLE: steering and brakes, not NVIDIA's
      </text>
      {/* A judge Hyperion's material does not name: a ghost, not a region. */}
      {drift?.rule === "third-voter" && (
        <g className="ghost-judge" pointerEvents="none">
          <rect
            x={26.4 + MARGIN}
            y={23.2 + MARGIN}
            width={9.6}
            height={3.6}
            rx={0.8}
            fill="none"
            stroke="#8fa3bf"
            strokeWidth={0.25}
            strokeDasharray="0.8 0.6"
          />
          <text x={31.2 + MARGIN} y={25.5 + MARGIN} textAnchor="middle" fontSize={1.3} fill="#a3b1c6">
            3rd judge
          </text>
        </g>
      )}
      {drift && <DriftStrip {...drift} width={W} top={H + 4 + (ledger ? BAND : 0)} />}
      {ledger && (
        <AuthorityLedger
          {...ledger}
          compact={narrow}
          width={W}
          top={H + 4}
          laneB={laneB && { x: rx(laneB), y: ry(laneB), w: laneB.w }}
        />
      )}
    </svg>
    </MapFrame>
  );
}
