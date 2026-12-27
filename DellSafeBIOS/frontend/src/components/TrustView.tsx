import type { StepEvidence, TrustMap, TrustRegion, RegionKind } from "../types";
import { EvidenceLayer } from "./EvidenceLayer";
import type { Tone } from "./EvidenceLayer";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so the
// map is data (anatomy.py), not code. The `active` set lights regions up
// during trace playback. Two outlines are derived from the region kinds: the
// device (the bounding box of every on-device kind) and, inside it, the line
// between the operating-system layer and the firmware beneath it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["os", "agent", "record", "capture", "firmware", "selfcheck", "me", "link", "reference", "verifier", "console"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that are part of the device, and those below its OS.
const DEVICE_KINDS: RegionKind[] = [
  "os", "agent", "record", "capture", "firmware", "selfcheck", "me",
];
const FIRMWARE_KINDS: RegionKind[] = ["firmware", "selfcheck", "me"];
const DEVICE_PAD = 1.1;

function bounds(rs: TrustRegion[]) {
  return {
    x0: Math.min(...rs.map((r) => r.x)),
    y0: Math.min(...rs.map((r) => r.y)),
    x1: Math.max(...rs.map((r) => r.x + r.w)),
    y1: Math.max(...rs.map((r) => r.y + r.h)),
  };
}

export function TrustView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  reach,
  evidence,
}: {
  anatomy: TrustMap;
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
  // Regions an assumed attacker can reach (TI-089), ringed with dashes.
  reach?: string[] | null;
  // The current step's bytes and digests (DCI-336). Without it the map
  // draws exactly as before.
  evidence?: StepEvidence | null;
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
  const rx = (r: TrustRegion) => r.x + MARGIN;
  const ry = (r: TrustRegion) => r.y + MARGIN;
  // The device outline, and the line below which the firmware sits.
  const device = anatomy.regions.filter((r) => DEVICE_KINDS.includes(r.kind));
  const firmware = device.filter((r) => FIRMWARE_KINDS.includes(r.kind));
  const osLayer = device.filter((r) => !FIRMWARE_KINDS.includes(r.kind));
  const deviceBox = device.length > 0 ? bounds(device) : null;
  const osLine =
    firmware.length > 0 && osLayer.length > 0
      ? (bounds(osLayer).y1 + bounds(firmware).y0) / 2
      : null;
  // Where the evidence layer draws, in the colours each region's label has.
  const tone = (id: string): Tone | null => {
    const r = anatomy.regions.find((x) => x.id === id);
    if (!r) return null;
    const lit = r.id === selected || (active?.has(r.id) ?? false);
    return {
      box: { x: rx(r), y: ry(r), w: r.w, h: r.h },
      ink: KIND_STYLE[r.kind].stroke,
      text: lit ? "var(--accent)" : KIND_STYLE[r.kind].text,
    };
  };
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
      {/* The device, outlined under its parts, with the line that
          separates the operating system from the firmware beneath it. */}
      <g className="device-outline" pointerEvents="none">
        {deviceBox && (
          <rect
            x={deviceBox.x0 + MARGIN - DEVICE_PAD}
            y={deviceBox.y0 + MARGIN - DEVICE_PAD}
            width={deviceBox.x1 - deviceBox.x0 + 2 * DEVICE_PAD}
            height={deviceBox.y1 - deviceBox.y0 + 2 * DEVICE_PAD}
            rx={1}
            fill="#101a2a"
            stroke="#3a4a6b"
            strokeOpacity={0.8}
            strokeWidth={0.22}
          />
        )}
        {deviceBox && osLine !== null && (
          <>
            <line
              x1={deviceBox.x0 + MARGIN}
              x2={deviceBox.x1 + MARGIN}
              y1={osLine + MARGIN}
              y2={osLine + MARGIN}
              stroke="#5a6b82"
              strokeWidth={0.2}
              strokeDasharray="1 0.7"
            />
            <text
              x={deviceBox.x0 + MARGIN + 0.4}
              y={osLine + MARGIN + 2.4}
              fill="#8494aa"
              fontSize={1.5}
              letterSpacing={0.25}
            >
              BELOW THE OPERATING SYSTEM
            </text>
          </>
        )}
      </g>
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
      {evidence && (
        <EvidenceLayer
          evidence={evidence}
          image={tone("bios-image")}
          measured={tone("dtd-agent")}
          reference={tone("known-good")}
          elbowX={
            deviceBox
              ? deviceBox.x1 + MARGIN + DEVICE_PAD + 0.7
              : anatomy.width / 2
          }
        />
      )}
      {anatomy.regions
        .filter((r) => reach?.includes(r.id))
        .map((r) => (
          <g key={`reach-${r.id}`} className="attacker-reach" pointerEvents="none">
            <rect
              x={rx(r) - 0.5}
              y={ry(r) - 0.5}
              width={r.w + 1}
              height={r.h + 1}
              rx={1}
              fill="none"
              stroke="#ff8a5c"
              strokeWidth={0.45}
              strokeDasharray="1.2 0.8"
            />
            <text
              x={rx(r) + r.w / 2}
              y={ry(r) + r.h - 1}
              textAnchor="middle"
              fill="#ff8a5c"
              fontSize={1.3}
            >
              in reach (assumed)
            </text>
          </g>
        ))}
      {/* Orientation: the device on the left, everything off it on the right. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ON THE DEVICE — measures
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        OFF THE HOST — decides
      </text>
    </svg>
    </MapFrame>
  );
}
