import type { ClusterAnatomy, ClusterRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven cluster floorplan renderer: draws whatever regions the backend
// sends, so a bigger or different cluster is data (anatomy.py), not code —
// same principle as the GPU app's AnatomyView and the chassis twins'
// ChassisView. The `active` set lights regions up during first-run playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["compute", "memory", "storage", "boot", "network", "management", "power", "fabric"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A refused region: the error token for the outline, a dark red wash for the
// fill so the label stays legible on the dark diagram.
const FAILED_FILL = "#3a1216";
const FAILED_TEXT = "#ff8a94";

// The maintenance scenarios' capacity drawing (DCI-129): a fill bar on each
// node's NVMe block and one datastore bar under the map with the drain line
// drawn across it. Every number is the backend's; nothing is computed here
// but positions.
const GAUGE_H = 11; // extra height under the orientation labels
const BAR_TRACK = "#0d1420";
const BAR_FILL = "#4fa3e3";
const BAR_OVER = "#e5484d";
const BAR_TEXT = "#dfe7f1";
const LINE_SHORT = "#f2f5f9";
const LINE_LONG = "#ffb454";
const GAUGE_LABEL = "#aab7c8";

export interface DrainDrawing {
  // Each host's own fill now, percent, in node order.
  nodeFillPct: number[];
  // Datastore fill at the request, percent of raw capacity with every host in.
  fillPct: number;
  // The line inside the 24-hour window, and the line that applies now.
  drainLinePct: number;
  appliedLinePct: number;
  // Points of fill above the applied line; zero on a trace that runs.
  abovePct: number;
}

const pct = (v: number) => `${Number(v.toFixed(1))}%`;

export function ClusterView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  drain,
}: {
  // Maintenance scenarios only: per-node fill bars and the datastore bar.
  drain?: DrainDrawing | null;
  anatomy: ClusterAnatomy;
  active?: Set<string>;
  // Regions a failure scenario marks as refused: drawn in the error colour
  // with a dashed outline, so they never read as merely idle.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the floorplan draws as before.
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
  const rx = (r: ClusterRegion) => r.x + MARGIN;
  const ry = (r: ClusterRegion) => r.y + MARGIN;
  // The full view is W x (H + 4): the outline plus the orientation labels.
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const below = 4 + (drain ? GAUGE_H : 0);
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + below) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + below}`;
  // Node order is the order the storage blocks arrive in (n1, n2, ...).
  const storage = anatomy.regions.filter((r) => r.kind === "storage");
  const over = (drain?.abovePct ?? 0) > 0;
  const gx = (p: number) => MARGIN + (anatomy.width * p) / 100;
  const gy = H + 4.6;
  const longLine =
    drain && drain.appliedLinePct !== drain.drainLinePct ? drain.appliedLinePct : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} cluster floorplan`}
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
        const isFailed = failed?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isFailed
          ? "var(--dell-error)"
          : isSel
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
              fill={
                isFailed
                  ? FAILED_FILL
                  : isActive
                    ? KIND_ACTIVE_FILL[r.kind]
                    : style.fill
              }
              stroke={stroke}
              strokeWidth={isFailed || isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={isFailed ? "1.2 0.7" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={isFailed ? FAILED_TEXT : isSel || isActive ? "var(--accent)" : style.text}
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
                fill={isFailed ? FAILED_TEXT : isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {drain &&
        storage.map((r, i) => {
          const fill = drain.nodeFillPct[i];
          if (fill === undefined) return null;
          const bx = rx(r) + 1.2;
          const bw = r.w - 2.4;
          const by = ry(r) + 5.4;
          return (
            <g key={`fill-${r.id}`} className="node-fill" pointerEvents="none">
              <rect x={bx} y={by} width={bw} height={2} rx={0.4} fill={BAR_TRACK} />
              <rect
                x={bx}
                y={by}
                width={(bw * Math.min(fill, 100)) / 100}
                height={2}
                rx={0.4}
                fill={BAR_FILL}
              />
              <text
                x={rx(r) + r.w / 2}
                y={by + 4.6}
                textAnchor="middle"
                fill={BAR_TEXT}
                fontSize={1.8}
              >
                {fill === 0 ? "empty" : pct(fill)}
              </text>
            </g>
          );
        })}
      {drain && (
        <g className="drain-gauge" pointerEvents="none">
          <text x={MARGIN} y={gy + 1.4} fill={GAUGE_LABEL} fontSize={1.8}>
            {`Datastore ${pct(drain.fillPct)} full at the request`}
          </text>
          <rect
            x={MARGIN}
            y={gy + 2.8}
            width={anatomy.width}
            height={2.6}
            rx={0.5}
            fill={BAR_TRACK}
            stroke="#1f2935"
            strokeWidth={0.25}
          />
          <rect
            className={over ? "drain-fill drain-fill-over" : "drain-fill"}
            x={MARGIN}
            y={gy + 2.8}
            width={(anatomy.width * Math.min(drain.fillPct, 100)) / 100}
            height={2.6}
            rx={0.5}
            fill={over ? BAR_OVER : BAR_FILL}
          />
          {/* Thin rects, not lines: a zero-width line has no box to find. */}
          <rect
            className="drain-line"
            x={gx(drain.drainLinePct) - 0.2}
            y={gy + 2}
            width={0.4}
            height={4.2}
            fill={LINE_SHORT}
            opacity={longLine === null ? 1 : 0.55}
          />
          <text
            x={Math.min(gx(drain.drainLinePct), W - MARGIN)}
            y={gy + 8.6}
            textAnchor={drain.drainLinePct > 80 ? "end" : "middle"}
            fill={GAUGE_LABEL}
            fontSize={1.8}
          >
            {longLine === null
              ? `drain line ${pct(drain.drainLinePct)}`
              : `inside 24 h ${pct(drain.drainLinePct)}`}
          </text>
          {longLine !== null && (
            <>
              <rect
                className="drain-line-long"
                x={gx(longLine) - 0.2}
                y={gy + 2}
                width={0.4}
                height={4.2}
                fill={LINE_LONG}
              />
              <text
                x={gx(longLine)}
                y={gy + 1.4}
                textAnchor="middle"
                fill={LINE_LONG}
                fontSize={1.8}
              >
                {`drain line past 24 h ${pct(longLine)}`}
              </text>
            </>
          )}
        </g>
      )}
      {/* Orientation: drive-bay front vs NIC/power rear, as on the chassis twins. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — NVMe drive bays
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — NIC &amp; power
      </text>
    </svg>
    </MapFrame>
  );
}
