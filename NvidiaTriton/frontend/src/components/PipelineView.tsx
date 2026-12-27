import type { PipelineAnatomy, PipelineRegion, RegionKind } from "../types";
import { ExecutionsStrip, STRIP_H, type Executions } from "./ExecutionsStrip";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven request-path renderer: draws whatever regions the backend
// sends, so another lane or another instance is data (anatomy.py), not code.
// The links are all derived from region kinds: clients to the frontend, the
// frontend to each lane's queue, queue to batcher to instance in the top
// lane, queue straight to instance in the baseline lane, and each instance
// to the GPU.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["client", "frontend", "queue", "batcher", "instance", "gpu", "baseline", "config", "metrics"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function PipelineView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  executions,
}: {
  anatomy: PipelineAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, in the map's own units (the compare view's
  // outlines).
  overlay?: React.ReactNode;
  // Both lanes' GPU executions on one clock, drawn under the map (DCI-281).
  executions?: Executions;
}) {
  // The reader's camera (pan, zoom) until a tour brings its own; then the
  // keyboard and screen-reader structure of the map (twin-ui: a11y/, panzoom/).
  const mapH = anatomy.height + (executions ? STRIP_H : 0);
  const panZoom = usePanZoom({
    id: anatomy.name,
    width: anatomy.width,
    height: mapH,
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
  const rx = (r: PipelineRegion) => r.x + MARGIN;
  const ry = (r: PipelineRegion) => r.y + MARGIN;

  const cy = (r: PipelineRegion) => ry(r) + r.h / 2;

  const one = (k: RegionKind) => anatomy.regions.find((r) => r.kind === k);
  const clients = one("client");
  const frontend = one("frontend");
  const queue = one("queue");
  const batcher = one("batcher");
  const instance = one("instance");
  const gpu = one("gpu");
  // The baseline lane, left to right: its queue, then its instance.
  const baseline = anatomy.regions
    .filter((r) => r.kind === "baseline")
    .sort((p, q) => p.x - q.x);
  const lit = (r?: PipelineRegion) => !!r && (active?.has(r.id) ?? false);

  // One hop of the request path: from a's right edge to b's left edge, at
  // the height of whichever block is shorter (so lines stay inside a lane).
  const hops: {
    key: string;
    a: PipelineRegion;
    b: PipelineRegion;
    color: string;
    dashed?: boolean;
  }[] = [];
  const hop = (
    a: PipelineRegion | undefined,
    b: PipelineRegion | undefined,
    color: string,
    dashed?: boolean,
  ) => {
    if (a && b) hops.push({ key: `${a.id}-${b.id}`, a, b, color, dashed });
  };
  hop(clients, frontend, KIND_STYLE.client.text);
  hop(frontend, queue, KIND_STYLE.queue.text);
  hop(queue, batcher, KIND_STYLE.batcher.text);
  hop(batcher, instance, KIND_STYLE.batcher.text);
  // With batching off there is no batcher: the queue feeds the instance.
  if (!batcher) hop(queue, instance, KIND_STYLE.queue.text);
  hop(instance, gpu, KIND_STYLE.gpu.text);
  hop(frontend, baseline[0], KIND_STYLE.baseline.text, true);
  for (let i = 0; i + 1 < baseline.length; i++) {
    hop(baseline[i], baseline[i + 1], KIND_STYLE.baseline.text, true);
  }
  hop(baseline[baseline.length - 1], gpu, KIND_STYLE.baseline.text, true);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / mapH)
      }`
    : `0 0 ${W} ${mapH + 2 * MARGIN + 4}`;

  const renderRegion = (r: PipelineRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "baseline";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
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
          // The comparison configuration is always drawn dashed.
          strokeDasharray={isGhost ? "1.2 0.9" : undefined}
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
            y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: request-path map`}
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

      {/* The request path, one hop at a time. A hop is drawn heavy only
          while the blocks at both of its ends are lit. */}
      <g fill="none">
        {hops.map(({ key, a, b, color, dashed }) => {
          const busy = lit(a) && lit(b);
          const y = a.h <= b.h ? cy(a) : cy(b);
          return (
            <line
              key={key}
              x1={rx(a) + a.w}
              y1={y}
              x2={rx(b)}
              y2={y}
              stroke={busy ? color : "#2b3950"}
              strokeWidth={busy ? 0.5 : 0.25}
              strokeDasharray={dashed ? "0.9 0.7" : undefined}
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}
      {overlay}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ← REQUESTS IN
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE GPU, TWO CONFIGURATIONS →
      </text>
      {executions && (
        <ExecutionsStrip
          {...executions}
          x={MARGIN}
          y={H + 4}
          width={anatomy.width}
          dynamicStyle={KIND_STYLE.batcher}
          singleStyle={KIND_STYLE.baseline}
        />
      )}
    </svg>
    </MapFrame>
  );
}
