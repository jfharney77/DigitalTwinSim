import type { MonitorAnatomy, PanelRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven monitor renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Pixel zones are painted from the
// trace: each zone's fill is its delivered luminance (a zone at 0 nits is
// drawn black, because it is off), and a thin bar along its bottom edge shows
// its share of the wear ledger. No backlight is drawn anywhere, because the
// panel has none.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const PEAK_NITS = 1300;

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["pixels", "drive", "tcon", "care", "scaler", "input", "hub", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for non-pixel regions carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// Luminance → lightness on a log scale, so 8 nits is visibly not black and
// 1,300 nits is not off the chart. Zero is black: the pixel is off.
function lightness(nits: number): number {
  if (nits <= 0) return 0;
  return 14 + 76 * Math.min(1, Math.log10(1 + nits) / Math.log10(1 + PEAK_NITS));
}

function fmtNits(n: number): string {
  return n >= 100 ? `${Math.round(n)} nits` : `${Math.round(n * 10) / 10} nits`;
}

export function MonitorView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  zoneNits,
  zoneWear,
  leadZone,
  zoneHeadroom,
}: {
  anatomy: MonitorAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Trace mode: delivered luminance and cumulative wear per pixel zone.
  zoneNits?: Record<string, number>;
  zoneWear?: Record<string, number>;
  leadZone?: string | null;
  // DCI-143: share of each zone's compensation headroom left (1 = none spent).
  zoneHeadroom?: Record<string, number>;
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
  const rx = (r: PanelRegion) => r.x + MARGIN;
  const ry = (r: PanelRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const maxWear = zoneWear ? Math.max(0, ...Object.values(zoneWear)) : 0;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} map: twelve self-emitting pixel zones over drivers and electronics, with no backlight`}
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
        const isPixels = r.kind === "pixels";
        const nits = isPixels ? zoneNits?.[r.id] : undefined;
        const painted = nits !== undefined;
        const light = painted ? lightness(nits) : 0;
        const wear = isPixels ? zoneWear?.[r.id] : undefined;
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 2.4 && hSize >= 0.9;
        let fill = isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill;
        if (painted) fill = nits > 0 ? `hsl(210 12% ${light}%)` : "#000000";
        // A painted zone is a neutral grey of `light`% lightness. Black or
        // white, whichever contrasts more: for this blue-grey they tie near 47% (about 4.5:1 each),
        // so the text never drops under 4.5:1 at any brightness (DCI-035).
        const onLight = painted && light > 47;
        const textFill = painted
          ? onLight
            ? "#000000"
            : "#ffffff"
          : isSel || isActive
            ? "var(--accent)"
            : style.text;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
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
              rx={isPixels ? 0 : 0.8}
              fill={fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
            />
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={textFill}
                fontSize={hSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
            {painted && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + 1}
                textAnchor="middle"
                fill={textFill}
                fontSize={1.9}
                className="zone-nits"
              >
                {nits > 0 ? fmtNits(nits) : "off · 0 W"}
              </text>
            )}
            {isPixels && zoneHeadroom?.[r.id] !== undefined && (
              <HeadroomPip x={rx(r) + r.w - 2.2} y={ry(r) + 1} h={r.h - 3.4} left={zoneHeadroom[r.id]} />
            )}
            {wear !== undefined && (
              <>
                <rect
                  x={rx(r) + 1}
                  y={ry(r) + r.h - 1.9}
                  width={maxWear > 0 ? ((r.w - 2) * wear) / maxWear : 0}
                  height={0.9}
                  fill={r.id === leadZone ? "#e0a030" : "#8a6a2a"}
                  className="zone-wear"
                />
                <text
                  x={rx(r) + 1}
                  y={ry(r) + r.h - 2.5}
                  // The zone's own text colour: it already flips with the
                  // zone's brightness (the amber was under 3:1 on mid greys).
                  fill={textFill}
                  fontSize={1.3}
                >
                  wear {Math.round(wear)} nit-h
                </text>
              </>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        TOP — the panel: every pixel its own light
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BOTTOM — drivers and electronics · no backlight
      </text>
    </svg>
    </MapFrame>
  );
}

// DCI-143: a small vertical gauge, filled to the share of the zone's
// compensation headroom still unspent. Empty means the zone can no longer
// be driven harder to match its neighbours.
export function HeadroomPip({ x, y, h, left }: { x: number; y: number; h: number; left: number }) {
  const f = Math.max(0, Math.min(1, left));
  return (
    <g className="headroom-pip" pointerEvents="none">
      <rect x={x} y={y} width={1.2} height={h} fill="none" stroke="#8494aa" strokeWidth={0.15} />
      <rect x={x} y={y + h * (1 - f)} width={1.2} height={h * f} fill={f > 0.25 ? "#4fbf8f" : f > 0 ? "#e0a030" : "#c8281e"} />
    </g>
  );
}
