import type { StackAnatomy, StackRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. The container and host
// outlines are derived from each region's `zone` field. The `active` set
// lights regions up during playback, and four paths are derived from it by
// region kind: the selector reading the manifest and the GPUs, a download
// from the registry into the cache, a load from the cache into the
// backend, and a request from the application through the proxy.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  container: "INSIDE THE CONTAINER",
  host: "ON THE HOST",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["client", "proxy", "manifest", "selector", "downloader", "backend", "gpu", "cache", "edge", "registry"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function tileBoxes(regions: StackRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (!(r.zone in ZONE_LABEL)) continue;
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

export function StackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  notes,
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
  // A second line inside a region, keyed by region kind: what the trace
  // says is in it at this step (the GPUs seen, the profile chosen, the
  // gigabytes cached).
  notes?: Partial<Record<RegionKind, string>>;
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
  const rx = (r: StackRegion) => r.x + MARGIN;
  const ry = (r: StackRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const by = (kind: RegionKind) => anatomy.regions.find((r) => r.kind === kind);
  const lit = (r?: StackRegion) => !!r && (active?.has(r.id) ?? false);
  const cx = (r: StackRegion) => rx(r) + r.w / 2;
  const cy = (r: StackRegion) => ry(r) + r.h / 2;

  const arrow = (
    key: string,
    x1: number,
    y1: number,
    x2: number,
    y2: number,
    label?: string,
  ) => {
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len;
    const uy = (y2 - y1) / len;
    const bx = x2 - ux * 1.6;
    const by2 = y2 - uy * 1.6;
    return (
      <g key={key} className="link-flow" pointerEvents="none">
        <line
          x1={x1}
          y1={y1}
          x2={bx}
          y2={by2}
          stroke="var(--accent)"
          strokeWidth={0.45}
        />
        <path
          d={`M ${x2} ${y2} L ${bx - uy * 0.9} ${by2 + ux * 0.9} L ${bx + uy * 0.9} ${by2 - ux * 0.9} z`}
          fill="var(--accent)"
        />
        {label && (
          <text
            x={(x1 + x2) / 2}
            y={Math.min(y1, y2) - 0.8}
            textAnchor="middle"
            fill="var(--accent)"
            fontSize={1.3}
            letterSpacing={0.15}
          >
            {label}
          </text>
        )}
      </g>
    );
  };

  const flows = () => {
    const client = by("client");
    const proxy = by("proxy");
    const manifest = by("manifest");
    const selector = by("selector");
    const downloader = by("downloader");
    const backend = by("backend");
    const gpu = by("gpu");
    const cache = by("cache");
    const registry = by("registry");
    const out = [];
    // The selector reads what could run (above) and what is there (below).
    if (lit(selector) && selector) {
      if (lit(manifest) && manifest) {
        out.push(arrow("m-s", cx(selector), ry(manifest) + manifest.h, cx(selector), ry(selector)));
      }
      if (lit(gpu) && gpu && !lit(client)) {
        out.push(arrow("g-s", cx(selector), ry(gpu), cx(selector), ry(selector) + selector.h));
      }
    }
    // A download: registry, across the edge, to the downloader, into the cache.
    if (lit(registry) && registry && downloader && cache) {
      out.push(
        arrow("r-d", rx(registry), cy(downloader), rx(downloader) + downloader.w, cy(downloader), "model files"),
      );
      // Not when the cache is inside the container: the host's stays dark.
      if (lit(cache)) {
        out.push(arrow("d-c", cx(downloader) + 3, ry(downloader) + downloader.h, cx(cache) + 3, ry(cache)));
      }
    }
    // A load: the cache into the backend.
    if (lit(cache) && lit(backend) && cache && backend) {
      out.push(arrow("c-b", cx(cache) - 3, ry(cache), cx(cache) - 3, ry(backend) + backend.h));
    }
    // A request: the application to the proxy, the proxy to the backend.
    if (lit(client) && lit(proxy) && client && proxy && backend) {
      out.push(arrow("a-p", rx(client) + client.w, cy(backend), rx(proxy), cy(backend)));
      out.push(arrow("p-b", rx(proxy) + proxy.w, cy(backend), rx(backend), cy(backend)));
    }
    return out;
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: the application, the proxy on port 8000, the container with its manifest, selector, downloader and backend, the GPUs and the cache on the host, and the model registry beyond the network edge`}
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
            {ZONE_LABEL[tile]}
          </text>
        </g>
      ))}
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
        const note = notes?.[r.kind];
        const noteSize = note
          ? Math.min(1.5, (r.w - 1.6) / (note.length * 0.6))
          : 0;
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
                y={ry(r) + 2.6}
                textAnchor="middle"
                fill={isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {showLabel && note && noteSize >= 0.8 && (
              <text
                className="region-note"
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.4}
                textAnchor="middle"
                fill="#c8d4e6"
                fontSize={noteSize}
                letterSpacing={0.1}
              >
                {note}
              </text>
            )}
          </g>
        );
      })}
      {flows()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the application sees port 8000
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the registry, for downloads only
      </text>
    </svg>
    </MapFrame>
  );
}
