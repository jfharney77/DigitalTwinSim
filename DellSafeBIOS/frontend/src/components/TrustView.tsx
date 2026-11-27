import type { TrustMap, TrustRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions the backend sends, so the
// map is data (anatomy.py), not code. The `active` set lights regions up
// during trace playback. Two outlines are derived from the region kinds: the
// device (the bounding box of every on-device kind) and, inside it, the line
// between the operating-system layer and the firmware beneath it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  os: { fill: "#1a2233", stroke: "#3a4a6b", text: "#7a90c0" },
  agent: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  record: { fill: "#1f2a2e", stroke: "#3f5a66", text: "#7aa5b5" },
  capture: { fill: "#2a1f2e", stroke: "#5a4066", text: "#b07ac0" },
  firmware: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  selfcheck: { fill: "#33301a", stroke: "#7a7030", text: "#d6c860" },
  me: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  link: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  reference: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  verifier: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  console: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  os: "#283655",
  agent: "#1d4555",
  record: "#2f454d",
  capture: "#45304a",
  firmware: "#4a3318",
  selfcheck: "#575020",
  me: "#3a2a4a",
  link: "#3a3355",
  reference: "#24452e",
  verifier: "#1d4a45",
  console: "#4a2a24",
};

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
  camera,
  regionLook,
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
}) {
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
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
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
              fill="#5a6b82"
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
      {/* Orientation: the device on the left, everything off it on the right. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ON THE DEVICE — measures
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        OFF THE HOST — decides
      </text>
    </svg>
  );
}
