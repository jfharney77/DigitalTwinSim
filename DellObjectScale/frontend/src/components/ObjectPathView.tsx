import type { ObjectAnatomy, ObjectRegion, PathLink, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven object-path renderer: draws whatever regions and links the
// backend sends, so a bigger cluster is data (anatomy.py), not code. The
// paths are drawn from anatomy.links. A hop is drawn heavy only while both
// of its ends are lit, so on the search step the namespace band is visibly
// dark, and on every step the directory tree on the right is.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["client", "api", "router", "namespace", "erasure", "datanode", "search", "management", "ghost"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_LIT: Record<PathLink["kind"], string> = {
  request: "#c9a94f",
  name: "#8f7fff",
  data: "#6ab585",
  list: "#c9a94f",
  search: "#4fa08a",
};

// Two hops can join the same pair of blocks (resolving a key and listing
// both go from the handler to the namespace); nudge them apart.
const LINK_SHIFT: Record<PathLink["kind"], number> = {
  request: 0,
  name: -1.2,
  data: 1.2,
  list: 0.6,
  search: 0,
};

export function ObjectPathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  hollow,
  regionNote,
}: {
  anatomy: ObjectAnatomy;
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
  // Drawn over the regions, inside the map's margin (the compare view's
  // outlines round the parts that differ).
  overlay?: React.ReactNode;
  // The two orientation captions under the map. The compare view passes the
  // other design's; without them the map prints its own.
  captions?: string[];
  // Regions drawn hollow (dashed outline, faint fill): node columns that have
  // not joined the cluster on this step.
  hollow?: ReadonlySet<string>;
  // Extra words for a region's accessible name: what the node column holds
  // of the drawn chunk on this step.
  regionNote?: (id: string) => string | undefined;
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
  const rx = (r: ObjectRegion) => r.x + MARGIN;
  const ry = (r: ObjectRegion) => r.y + MARGIN;
  const cy = (r: ObjectRegion) => ry(r) + r.h / 2;
  const cx = (r: ObjectRegion) => rx(r) + r.w / 2;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const lit = (id: string) => active?.has(id) ?? false;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), hi);

  // Where a hop leaves one block and enters the next: straight across when
  // the blocks sit side by side, straight up or down when they are stacked.
  const ends = (a: ObjectRegion, b: ObjectRegion, shift: number) => {
    if (b.x >= a.x + a.w) {
      const y = clamp(cy(a), ry(b) + 1, ry(b) + b.h - 1);
      return { x1: rx(a) + a.w, y1: cy(a), x2: rx(b), y2: y };
    }
    if (b.x + b.w <= a.x) {
      const y = clamp(cy(a), ry(b) + 1, ry(b) + b.h - 1);
      return { x1: rx(a), y1: cy(a), x2: rx(b) + b.w, y2: y };
    }
    const down = b.y >= a.y + a.h;
    // Stacked blocks: a vertical hop at the narrower block's centre, kept
    // inside the wider one.
    const narrow = a.w <= b.w ? a : b;
    const wide = narrow === a ? b : a;
    const x = clamp(cx(narrow) + shift, rx(wide) + 0.6, rx(wide) + wide.w - 0.6);
    return {
      x1: x,
      y1: down ? ry(a) + a.h : ry(a),
      x2: x,
      y2: down ? ry(b) : ry(b) + b.h,
    };
  };

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: ObjectRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const isHollow = hollow?.has(r.id) ?? false;
    const a11y = a11yMap.region(r.id);
    const note = regionNote?.(r.id);
    return (
      <g
        key={r.id}
        {...a11y}
        aria-label={note ? `${a11y["aria-label"]}: ${note}` : a11y["aria-label"]}
        className={
          (isActive ? "an-region region-active" : "an-region") +
          (isHollow ? " region-hollow" : "")
        }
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
          fillOpacity={isHollow ? 0.4 : undefined}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The tree that is not there is always drawn dashed; so is a node
          // that has not joined yet, more finely.
          strokeDasharray={isGhost ? "1.2 0.9" : isHollow ? "0.7 0.5" : undefined}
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
      aria-label={`${anatomy.name}: object-path map`}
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

      {/* The paths, from the backend's link list. Hops that carry bytes or
          resolve a key are solid; listing and search hops are dashed. */}
      <g fill="none">
        {anatomy.links.map((link) => {
          const a = byId.get(link.a);
          const b = byId.get(link.b);
          if (!a || !b) return null;
          const busy = lit(a.id) && lit(b.id);
          const e = ends(a, b, LINK_SHIFT[link.kind]);
          return (
            <line
              key={`${link.kind}-${link.a}-${link.b}`}
              className={busy ? "path-link path-link-busy" : "path-link"}
              data-kind={link.kind}
              {...e}
              stroke={busy ? LINK_LIT[link.kind] : "#232e42"}
              strokeWidth={busy ? 0.5 : 0.2}
              strokeDasharray={
                link.kind === "list" || link.kind === "search" ? "0.9 0.7" : undefined
              }
              opacity={busy ? 0.95 : 0.8}
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}
      {overlay}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "ONE FLAT TABLE OF KEYS"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "ANY NUMBER OF NODES"}
      </text>
    </svg>
    </MapFrame>
  );
}
