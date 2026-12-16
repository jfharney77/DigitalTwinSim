import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code. The `active` set lights
// regions during playback: on the trace page those are the slots holding a
// part. With `lines` each region holding a part of the build is ringed
// with its line (deg C) for the chassis shown; `chassis` labels which side of
// the cabinet the I/O edge faces.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cpu", "dimm", "gpu", "storage", "boot", "network", "management", "cooling", "power", "filter"];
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
  lines,
  chassis,
  failed,
  ceilingNow,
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
  // Region id -> the build's lowest line there, deg C, in the chassis shown.
  lines?: Record<string, number | null>;
  chassis?: "front" | "rear";
  // Scenario psu-fail: the dead supply bay, and the build's line in force.
  failed?: string;
  ceilingNow?: number;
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
        const isDead = r.id === failed;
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
            data-failed={isDead ? "true" : undefined}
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
              fill={isDead ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={isDead ? "#8fa1b8" : stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isDead ? "1.2 0.8" : undefined}
            />
            {isDead && (
              <text x={rx(r) + r.w / 2} y={ry(r) + r.h - 1.5} textAnchor="middle" fill="#c3cfdd" fontSize={1.6}>
                failed
              </text>
            )}
            {lines && r.id in lines && !isDead && (
              <g className="xr-line">
                <rect
                  x={rx(r) + r.w - 9.2}
                  y={ry(r) + r.h - 3.6}
                  width={8.6}
                  height={3}
                  rx={1.5}
                  fill="#0d1420"
                  stroke="var(--accent)"
                  strokeWidth={0.3}
                />
                <text
                  x={rx(r) + r.w - 4.9}
                  y={ry(r) + r.h - 1.5}
                  textAnchor="middle"
                  fill="var(--accent)"
                  fontSize={1.6}
                >
                  {lines[r.id] === null ? "no row" : `≤ ${lines[r.id]} °C`}
                </text>
              </g>
            )}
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
      {ceilingNow !== undefined && (
        <g className="xr-now">
          <rect x={W - MARGIN - 27} y={H + 0.5} width={27} height={3.2} rx={1.6} fill="#0d1420" stroke="var(--accent)" strokeWidth={0.3} />
          <text x={W - MARGIN - 13.5} y={H + 2.7} textAnchor="middle" fill="var(--accent)" fontSize={1.7}>
            {`Line now: ≤ ${ceilingNow} °C`}
          </text>
        </g>
      )}
      {/* Orientation: the I/O edge (supplies, PCIe, OCP) is drawn at the top. */}
      <text x={MARGIN} y={H + 2.6} fill="#8fa1b8" fontSize={1.7} letterSpacing={0.3}>
        {chassis
          ? `TOP: the I/O edge, cabled from the ${chassis === "front" ? "front" : "back"} of the cabinet`
          : "TOP: the I/O edge (logical view)"}
      </text>
      {ceilingNow === undefined && (
        <text
          x={W - MARGIN}
          y={H + 2.6}
          textAnchor="end"
          fill="#8fa1b8"
          fontSize={1.7}
          letterSpacing={0.3}
        >
          Rings: each part's line in this chassis
        </text>
      )}
    </svg>
    </MapFrame>
  );
}
