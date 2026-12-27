import type { Anatomy, Limit, Region, RegionKind } from "../types";
import { useMemo } from "react";
import { FAMILY_COLOURS, MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { UNITS_PER_MM, mm, reading, stripGeometry } from "../strip";

// Data-driven map: draws whatever regions and wires the backend sends, so the
// layout is data (anatomy.py), not code. The monitor's outline is derived from
// each region's `zone` field. A connector is drawn heavy only while both of
// its ends are lit. The two regions of kind "pixels" are strips: each is ruled
// off in its monitor's pixels at one scale, and the current step's movement
// in one frame (`pan`, from the trace) is laid along it as a bar.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "videolink", "videoin", "controller", "panel", "heatsink", "vent", "power", "pixels"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The 4K strip takes the compute family's colours and the QHD strip the
// network family's, so the two monitors differ in hue as well as in words.
const STRIP_FAMILY: Record<string, (typeof FAMILY_COLOURS)["compute"]> = {
  "strip-q": FAMILY_COLOURS.compute,
  "strip-d": FAMILY_COLOURS.network,
};

const EDGE_COLOR: Record<string, string> = {
  video: "#7aa6d0",
  power: "#c98a4f",
};

// What the current step says about one monitor.
export interface StripReading {
  motionMm: number;
  detailMm: number;
  limit: Limit;
}

export interface PanReading {
  speedMmS: number;
  q: StripReading;
  d: StripReading;
  winner: string;
}

function connectors(anatomy: Anatomy) {
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const out: { a: Region; b: Region; path: string }[] = [];
  for (const w of anatomy.wires ?? []) {
    const a = byId.get(w.a);
    const b = byId.get(w.b);
    if (a && b) out.push({ a, b, path: w.path });
  }
  return out;
}

// Join two boxes edge to edge along the horizontal axis, whichever is left.
function ends(a: Region, b: Region) {
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function monitorBox(regions: Region[]) {
  const inside = regions.filter((r) => r.zone === "monitor");
  if (inside.length === 0) return null;
  return {
    x0: Math.min(...inside.map((r) => r.x)),
    y0: Math.min(...inside.map((r) => r.y)),
    x1: Math.max(...inside.map((r) => r.x + r.w)),
    y1: Math.max(...inside.map((r) => r.y + r.h)),
  };
}

function readingOf(regionId: string, pan: PanReading | undefined): StripReading | null {
  if (!pan) return null;
  if (regionId === "strip-q") return pan.q;
  if (regionId === "strip-d") return pan.d;
  return null;
}

export function PanView({
  anatomy,
  active,
  pan,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: Anatomy;
  active?: Set<string>;
  // The current step's movement and detail on each monitor; absent on the
  // pages that show the map without a trace, where the strips show pixels only.
  pan?: PanReading;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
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
  // The strips carry their reading in their names, so a screen reader hears
  // "AW2725Q · 4K, 240 Hz: 0.188 mm, set by movement" where the drawing shows it.
  const panKey = pan ? `${pan.speedMmS}` : "";
  const named = useMemo(
    () =>
      anatomy.regions.map((r) => {
        const got = readingOf(r.id, pan);
        return got ? { ...r, label: `${r.label}: ${reading(got.detailMm, got.limit)}` } : r;
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [anatomy.regions, panKey],
  );
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: named,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: Region) => r.x + MARGIN;
  const ry = (r: Region) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const monitor = monitorBox(anatomy.regions);
  const strips = anatomy.regions.filter((r) => r.kind === "pixels");
  const firstStrip = strips[0];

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
      {monitor && (
        <g className="zone-outline">
          <rect
            x={monitor.x0 + MARGIN - ZONE_PAD}
            y={monitor.y0 + MARGIN - ZONE_PAD}
            width={monitor.x1 - monitor.x0 + 2 * ZONE_PAD}
            height={monitor.y1 - monitor.y0 + 2 * ZONE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={monitor.x0 + MARGIN - ZONE_PAD + 0.6}
            y={monitor.y0 + MARGIN - ZONE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
          >
            AW2725Q
          </text>
        </g>
      )}
      {firstStrip && (
        // The scale both strips are ruled at: one millimetre of glass.
        <g className="strip-scale">
          <line
            x1={firstStrip.x + MARGIN}
            y1={firstStrip.y + MARGIN - 1.2}
            x2={firstStrip.x + MARGIN + UNITS_PER_MM}
            y2={firstStrip.y + MARGIN - 1.2}
            stroke="#8494aa"
            strokeWidth={0.25}
          />
          <text
            x={firstStrip.x + MARGIN + UNITS_PER_MM + 1}
            y={firstStrip.y + MARGIN - 0.75}
            fill="#8494aa"
            fontSize={1.3}
          >
            1 mm of glass at the scale of both strips. Squares are pixels; the bar is the movement in one frame.
          </text>
        </g>
      )}
      {connectors(anatomy).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "dock-link dock-link-live" : "dock-link"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const family = r.kind === "pixels" ? STRIP_FAMILY[r.id] : undefined;
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const label = r.label;
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const isStrip = r.kind === "pixels" && r.pitchMm !== null;
        const showLabel = !isStrip && !!label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !isStrip && !showLabel && !!label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : family ? family.stroke : style.stroke;
        const textFill = isSel || isActive ? "var(--accent)" : family ? family.text : style.text;
        const got = readingOf(r.id, pan);
        const g = isStrip ? stripGeometry(r, r.pitchMm ?? 0, got?.motionMm ?? 0) : null;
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
              data-winner={isStrip && pan ? (isActive ? "yes" : "no") : undefined}
              fill={family ? (isActive ? family.activeFill : family.fill) : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
            />
            {g && family && (
              <>
                <text x={rx(r) + 1.2} y={ry(r) + 3} fill={textFill} fontSize={1.5}>
                  {label}
                </text>
                <text x={rx(r) + 1.2} y={ry(r) + 5.6} fill={family.text} fontSize={1.25} className="strip-reading">
                  {got ? reading(got.detailMm, got.limit) : `${mm(r.pitchMm ?? 0)} mm pixel, ${r.hz} Hz`}
                </text>
                {Array.from({ length: g.cells }, (_, i) => (
                  <rect
                    key={i}
                    className="strip-cell"
                    x={g.x0 + MARGIN + i * g.cellW}
                    y={ry(r) + 0.9}
                    width={g.cellW}
                    height={2.6}
                    fill={i % 2 === 0 ? family.activeFill : "none"}
                    stroke={family.stroke}
                    strokeWidth={0.12}
                  />
                ))}
                <rect
                  x={g.x0 + MARGIN}
                  y={ry(r) + 4.3}
                  width={g.ruledW}
                  height={2.2}
                  fill="none"
                  stroke={family.stroke}
                  strokeWidth={0.1}
                  strokeDasharray="0.5 0.5"
                />
                {g.barW > 0 && (
                  <rect
                    className="strip-bar"
                    data-limit={got?.limit}
                    x={g.x0 + MARGIN}
                    y={ry(r) + 4.3}
                    width={g.barW}
                    height={2.2}
                    fill={family.base}
                  />
                )}
              </>
            )}
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2}
                textAnchor="middle"
                fill={textFill}
                fontSize={vSize}
                letterSpacing={0.2}
                transform={`rotate(-90 ${rx(r) + r.w / 2} ${ry(r) + r.h / 2})`}
              >
                {label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={textFill}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {label}
              </text>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.5}>
        Top: a graphics card, two cables and the AW2725Q
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.5}>
        Bottom: both monitors' pixels at one scale
      </text>
    </svg>
    </MapFrame>
  );
}
