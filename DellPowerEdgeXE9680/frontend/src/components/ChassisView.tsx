import type { ServerAnatomy, ServerRegion, RegionKind } from "../types";
import {
  defaultGauge,
  fence,
  fencePath,
  gaugeText,
  gpuBoxes,
  labelFit,
  railPieces,
  rails,
  spokes,
  wallLit,
  wallSummary,
} from "../wallGeometry";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven chassis floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "nvswitch", "compute", "network", "storage", "cooling", "power", "management"];
export const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
export const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  wall,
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
  // DCI-376: the trace's two counters. With them the map draws the chassis
  // wall (domain fence, NVLink spokes, GPU-to-NIC rails, wall gauge); without
  // them it draws exactly as before.
  wall?: { gpusInDomain: number; nicsUp: number };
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
      aria-label={`${anatomy.name} chassis floorplan`}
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
        // Fit the label to the region (wallGeometry.labelFit): shrink to fit
        // horizontally, fall back to a rotated label for tall-narrow blocks,
        // else tooltip only.
        const { hSize, vSize, showLabel, showVLabel } = labelFit(r);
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
      {wall && <WallLayer anatomy={anatomy} wall={wall} />}
      {/* Orientation: top-down into the chassis; air flows left to right. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — NVMe bay &amp; fan wall
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — per-GPU NICs &amp; PSUs
      </text>
    </svg>
    </MapFrame>
  );
}

const WALL_DIM = "#8494aa";
const WALL_LIT = "var(--accent)";
const WALL_TEXT_LIT = "#dbe4f0";

// DCI-376: the chassis wall, drawn over the regions and under no pointer
// (pointer-events: none on the group, so every region still takes its click).
// Geometry is wallGeometry.ts; what is lit comes from the two counters.
function WallLayer({
  anatomy,
  wall,
}: {
  anatomy: ServerAnatomy;
  wall: { gpusInDomain: number; nicsUp: number };
}) {
  const count = gpuBoxes(anatomy.regions).length;
  const f = fence(anatomy.regions);
  if (!f || count === 0) return null;
  const gauge = defaultGauge(count);
  const lit = wallLit(wall, count);
  // The gauge stands in the rear margin, at the wall itself: two bars on one
  // scale, the outer one the inner one's length over the ratio.
  const barTop = MARGIN + 14;
  const barLen = 27;
  const barX = anatomy.width + MARGIN + 0.55;
  return (
    <g
      className="wall-layer"
      role="img"
      aria-label={wallSummary(wall, gauge)}
      transform={`translate(${MARGIN} ${MARGIN})`}
      style={{ pointerEvents: "none" }}
    >
      <path
        className={lit.fused ? "wall-fence wall-fence-closed" : "wall-fence"}
        d={fencePath(anatomy.regions)}
        fill="none"
        stroke={lit.fused ? WALL_LIT : WALL_DIM}
        strokeWidth={lit.fused ? 0.45 : 0.3}
        strokeDasharray={lit.fused ? undefined : "1.4 1"}
      />
      {spokes(anatomy.regions).map((s) => (
        <line
          key={`s${s.index}`}
          className={lit.fused ? "wall-spoke wall-spoke-lit" : "wall-spoke"}
          x1={s.x1}
          y1={s.y1}
          x2={s.x2}
          y2={s.y2}
          stroke={lit.fused ? WALL_LIT : WALL_DIM}
          strokeWidth={s.width}
          strokeLinecap="round"
          opacity={lit.fused ? 0.6 : 0.18}
        />
      ))}
      {rails(anatomy.regions, gauge).map((r) => {
        const up = r.index <= lit.rails;
        return railPieces(anatomy.regions, r).map((piece, j) => (
          <line
            key={`r${r.index}-${j}`}
            className={up ? "wall-rail wall-rail-lit" : "wall-rail"}
            x1={piece.x1}
            y1={r.y1}
            x2={piece.x2}
            y2={r.y2}
            stroke={up ? WALL_TEXT_LIT : WALL_DIM}
            strokeWidth={r.width}
            opacity={up ? 1 : 0.4}
          />
        ));
      })}
      {f.pips.map((p, i) => {
        const on = i < lit.pips;
        return (
          <circle
            key={`p${i}`}
            className={on ? "wall-pip wall-pip-on" : "wall-pip"}
            cx={p.x}
            cy={p.y}
            r={0.55}
            fill={on ? WALL_LIT : "#0d1420"}
            stroke={on ? WALL_LIT : WALL_DIM}
            strokeWidth={0.2}
          />
        );
      })}
      {f.label && (
        <text
          className="wall-label"
          x={f.label.x}
          y={f.label.y + 0.5}
          textAnchor="middle"
          fill={lit.fused ? WALL_TEXT_LIT : WALL_DIM}
          fontSize={1.4}
          letterSpacing={0.15}
        >
          NVLink domain: {lit.pips}
        </text>
      )}
      {lit.gauge && (
        <g className="wall-gauge-bars" transform={`translate(${-MARGIN} ${-MARGIN})`}>
          <rect x={barX} y={barTop} width={0.6} height={barLen} fill={WALL_LIT}>
            <title>{`${gauge.insideGBs} GB/s of NVLink inside the wall`}</title>
          </rect>
          <rect
            x={barX + 0.9}
            y={barTop}
            width={0.6}
            height={barLen / gauge.ratio}
            fill={WALL_TEXT_LIT}
          >
            <title>{`${gauge.outGBs} GB/s through the NICs, both ways`}</title>
          </rect>
        </g>
      )}
    </g>
  );
}

// The wall gauge in words, for under the map: the same two bars with their
// arithmetic. Shown once a NIC is up.
export function WallGauge({ wall }: { wall: { gpusInDomain: number; nicsUp: number } }) {
  const gauge = defaultGauge();
  if (!wallLit(wall, gauge.count).gauge) return null;
  const text = gaugeText(gauge);
  return (
    <div className="wall-gauge">
      <div className="wall-gauge-row">
        <span className="wall-gauge-bar wall-gauge-in" style={{ width: "9rem" }} />
        <span>{text.inside}</span>
      </div>
      <div className="wall-gauge-row">
        <span
          className="wall-gauge-bar wall-gauge-out"
          style={{ width: `${9 / gauge.ratio}rem`, marginRight: `${9 - 9 / gauge.ratio}rem` }}
        />
        <span>{text.out}</span>
      </div>
      <p className="wall-gauge-note">
        Per GPU: {gauge.perGpuInsideGBs} GB/s of NVLink on H100 and H200 boards (a B200 board
        doubles it) against {gauge.perGpuOutGBs} GB/s through its NIC, counted at the 400 Gb/s line
        rate in both directions. The bars and the lines on the map are drawn {gauge.ratio} to 1.
      </p>
    </div>
  );
}
