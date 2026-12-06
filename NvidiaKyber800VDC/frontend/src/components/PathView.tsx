import type { PathAnatomy, PathRegion, RegionKind, Zone } from "../types";
import { BusbarCrossSection } from "./BusbarCrossSection";
import type { CrossSectionBlock, CrossSectionState } from "../crossSection";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven power-path renderer: draws whatever regions the backend sends,
// so a different path is data (anatomy.py), not code. Zone outlines are
// derived from each region's `zone`, the connectors from `anatomy.powerPath`,
// and the 54 V counterfactual's parts (kind "ghost") are always drawn dashed
// and never lit. The `active` set lights regions up during playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["grid", "acdc", "protection", "busway", "storage", "feed", "busbar", "dcdc", "vrm", "load", "ghost"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying power in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const ZONE_LABEL: Record<Zone, string> = {
  facility: "FACILITY",
  row: "ROW",
  rack: "COMPUTE RACK",
};
const ZONES: Zone[] = ["facility", "row", "rack"];

// A connector between two blocks: horizontal where their vertical extents
// overlap, vertical where their horizontal extents do, else centre to centre.
function connector(a: PathRegion, b: PathRegion): [number, number, number, number] {
  const yLo = Math.max(a.y, b.y);
  const yHi = Math.min(a.y + a.h, b.y + b.h);
  if (yLo <= yHi && a.x + a.w <= b.x) {
    const y = (yLo + yHi) / 2;
    return [a.x + a.w, y, b.x, y];
  }
  const xLo = Math.max(a.x, b.x);
  const xHi = Math.min(a.x + a.w, b.x + b.w);
  if (xLo <= xHi) {
    const x = (xLo + xHi) / 2;
    return a.y < b.y ? [x, a.y + a.h, x, b.y] : [x, a.y, x, b.y + b.h];
  }
  return [a.x + a.w / 2, a.y + a.h / 2, b.x + b.w / 2, b.y + b.h / 2];
}

export function PathView({
  anatomy,
  active,
  failed,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  crossSection,
}: {
  anatomy: PathAnatomy;
  active?: Set<string>;
  // Failure scenarios: regions running short or down at this step.
  failed?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // The two orientation captions under the map. The compare view passes the
  // counterfactual's; without them the map prints its own, as before.
  captions?: string[];
  // The two busbars' copper cut across and drawn to scale, under the map
  // (DCI-041). The tour and the compare view leave it out.
  crossSection?: {
    state: CrossSectionState;
    block: CrossSectionBlock;
    step: number;
    labRun?: boolean;
  } | null;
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
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const zoneBox = (zone: Zone) => {
    const rs = anatomy.regions.filter((r) => r.zone === zone);
    if (rs.length === 0) return null;
    const x0 = Math.min(...rs.map((r) => r.x)) - 1.2;
    const x1 = Math.max(...rs.map((r) => r.x + r.w)) + 1.2;
    return { x: x0 + MARGIN, w: x1 - x0 };
  };

  // Connectors along the power path, plus a spur for anything real that is
  // off the path (storage) to the busway it hangs on.
  const links: { key: string; pts: [number, number, number, number]; lit: boolean }[] = [];
  anatomy.powerPath.forEach((id, i) => {
    const a = byId.get(id);
    const b = byId.get(anatomy.powerPath[i + 1]);
    if (!a || !b) return;
    links.push({
      key: `${a.id}-${b.id}`,
      pts: connector(a, b),
      lit: (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false),
    });
  });
  const busway = anatomy.regions.find((r) => r.kind === "busway");
  anatomy.regions
    .filter((r) => r.kind === "storage")
    .forEach((s) => {
      if (!busway) return;
      links.push({
        key: `${busway.id}-${s.id}`,
        pts: connector(busway, s),
        lit: (active?.has(s.id) ?? false) && (active?.has(busway.id) ?? false),
      });
    });

  const drawRegion = (r: PathRegion) => {
    const style = KIND_STYLE[r.kind];
    const ghost = r.kind === "ghost";
    const isSel = r.id === selected;
    const isFailed = !ghost && (failed?.has(r.id) ?? false);
    const isActive = !ghost && !isFailed && (active?.has(r.id) ?? false);
    const look = regionLook?.(r.id);
    const x = r.x + MARGIN;
    const y = r.y + MARGIN;
    // Fit the label to the region: shrink to fit horizontally, fall back to
    // a rotated label for tall-narrow blocks, else tooltip only.
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    // The power path runs along the centre line of the two thin blocks it
    // passes through, where a label would sit, so the moving flow markers
    // would cover it. Those two carry their label just above the block.
    const labelAbove = r.kind === "busway" || r.kind === "feed";
    const aboveSize = Math.min(1.8, (r.w + 4) / (len * 0.62));
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const textFill = isSel || isActive ? "var(--accent)" : style.text;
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
          x={x}
          y={y}
          width={r.w}
          height={r.h}
          rx={Math.min(0.8, r.w / 2)}
          fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          strokeDasharray={ghost ? "1.2 0.9" : undefined}
        />
        {showVLabel && (
          <text
            x={x + r.w / 2}
            y={y + r.h / 2}
            textAnchor="middle"
            fill={textFill}
            fontSize={vSize}
            letterSpacing={0.2}
            transform={`rotate(-90 ${x + r.w / 2} ${y + r.h / 2})`}
          >
            {r.label}
          </text>
        )}
        {showLabel && (
          <text
            x={x + r.w / 2}
            y={labelAbove ? y - 0.8 : y + (r.h < 6.5 ? r.h / 2 + hSize * 0.35 : 2.6)}
            textAnchor="middle"
            fill={textFill}
            fontSize={labelAbove ? aboveSize : hSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
        {/* The real busbar is too thin to hold its own label. */}
        {r.kind === "busbar" && (
          <text
            x={x + r.w / 2}
            y={y + r.h + 2.2}
            textAnchor="middle"
            fill={textFill}
            fontSize={1.35}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
      </g>
    );
  };

  return (
    <>
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} power path`}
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
      {ZONES.map((zone) => {
        const box = zoneBox(zone);
        if (!box) return null;
        return (
          <g key={zone}>
            <rect
              x={box.x}
              y={MARGIN + 3.5}
              width={box.w}
              height={anatomy.height - 5}
              rx={1}
              fill="#101a28"
              stroke="#1f2935"
              strokeWidth={0.3}
            />
            <text
              x={box.x + 1}
              y={MARGIN + 6.2}
              fill="#8494aa"
              fontSize={1.6}
              letterSpacing={0.3}
            >
              {ZONE_LABEL[zone]}
            </text>
          </g>
        );
      })}
      {anatomy.regions.filter((r) => r.kind === "ghost").map(drawRegion)}
      {links.map((l) => (
        <line
          key={l.key}
          x1={l.pts[0] + MARGIN}
          y1={l.pts[1] + MARGIN}
          x2={l.pts[2] + MARGIN}
          y2={l.pts[3] + MARGIN}
          stroke={l.lit ? "var(--accent)" : "#2e4c66"}
          strokeWidth={l.lit ? 0.6 : 0.35}
          strokeLinecap="round"
        />
      ))}
      {anatomy.regions.filter((r) => r.kind !== "ghost").map(drawRegion)}
      {overlay}
      {/* Orientation: the megawatt travels left to right. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "GRID — AC in"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "dashed = the 54 V design, not here · GPU — under one volt"}
      </text>
    </svg>
    </MapFrame>
    {crossSection && <BusbarCrossSection {...crossSection} />}
    </>
  );
}
