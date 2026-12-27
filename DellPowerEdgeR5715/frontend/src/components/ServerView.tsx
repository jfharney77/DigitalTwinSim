import type { ServerAnatomy, ServerRegion } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { KINDS } from "../kinds";
import { armAngle, armPose, litCores } from "../backupClock";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code. The `active` set lights
// regions during playback; under the map a strip names the front and rear.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const STRIP = 8; // the band under the map for the orientation labels

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  drives,
  cpu,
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
  // The trace step the drive arms are posed for: together while chunks are
  // written in order, scattered while they are read back. Without it the
  // arms are parked.
  drives?: { phase: string; step: number };
  // The processor's cores and how many are busy on this step: one mark a core.
  cpu?: { cores: number; busy: number };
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
        camera.h + (2 * MARGIN + STRIP) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + STRIP}`;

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
            {r.kind === "storage" &&
              // Twelve drives, three across and four down: a platter and its
              // arm each. Decoration; the pose is said in words under the map.
              Array.from({ length: 12 }, (_, i) => {
                const cx = rx(r) + ((i % 3) + 0.5) * (r.w / 3) - 0.4;
                const cy = ry(r) + 9 + Math.floor(i / 3) * ((r.h - 6) / 4);
                const pose = armPose(drives?.phase ?? "idle");
                const theta = ((270 - armAngle(pose, i, drives?.step ?? 0)) * Math.PI) / 180;
                const px = cx + 2.6;
                const py = cy + 2.6;
                return (
                  <g key={i} aria-hidden="true" className="drive-mark">
                    <circle cx={cx} cy={cy} r={2.3} fill="none" stroke={style.stroke} strokeWidth={0.3} opacity={0.8} />
                    <circle cx={cx} cy={cy} r={0.45} fill={style.stroke} opacity={0.8} />
                    <line
                      x1={px}
                      y1={py}
                      x2={px + 3.2 * Math.cos(theta)}
                      y2={py + 3.2 * Math.sin(theta)}
                      stroke={pose === "parked" ? style.stroke : style.text}
                      strokeWidth={0.45}
                      strokeLinecap="round"
                    />
                    <circle cx={px} cy={py} r={0.4} fill={style.stroke} />
                  </g>
                );
              })}
            {r.kind === "cpu" &&
              cpu &&
              // One mark a core, eight to a row; the busy ones are filled.
              Array.from({ length: cpu.cores }, (_, i) => {
                const rows = Math.ceil(cpu.cores / 8);
                const size = Math.min(1.5, (r.h - 5.5) / rows - 0.4);
                const lit = i < litCores(cpu.busy, cpu.cores);
                return (
                  <rect
                    key={i}
                    aria-hidden="true"
                    className={lit ? "core-mark core-busy" : "core-mark"}
                    x={rx(r) + 1.6 + (i % 8) * ((r.w - 3.2) / 8) + ((r.w - 3.2) / 8 - size) / 2}
                    y={ry(r) + 4.6 + Math.floor(i / 8) * (size + 0.4)}
                    width={size}
                    height={size}
                    rx={0.2}
                    fill={lit ? style.text : "none"}
                    stroke={style.stroke}
                    strokeWidth={0.2}
                  />
                );
              })}
            {r.kind === "dimm" &&
              // Twelve slots in the bank: decoration; the region's description says so.
              Array.from({ length: 12 }, (_, i) => (
                <line
                  key={i}
                  aria-hidden="true"
                  x1={rx(r) + ((i + 0.5) * r.w) / 12}
                  x2={rx(r) + ((i + 0.5) * r.w) / 12}
                  y1={ry(r) + 4.2}
                  y2={ry(r) + r.h - 1.2}
                  stroke={style.stroke}
                  strokeWidth={0.5}
                  opacity={0.7}
                />
              ))}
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
      <text x={MARGIN} y={H + 4.6} fill="#8a9bb2" fontSize={1.6} letterSpacing={0.3}>
        LEFT: the front, twelve drive bays
      </text>
      <text x={W - MARGIN} y={H + 4.6} textAnchor="end" fill="#8a9bb2" fontSize={1.6} letterSpacing={0.3}>
        RIGHT: the rear, slots and power
      </text>
    </svg>
    </MapFrame>
  );
}
