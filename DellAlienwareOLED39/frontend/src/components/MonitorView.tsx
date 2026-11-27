import type { MonitorAnatomy, PanelRegion, RegionKind } from "../types";

// Data-driven monitor renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. Pixel zones are painted from the
// trace: each zone's fill is its delivered luminance (a zone at 0 nits is
// drawn black, because it is off), and a thin bar along its bottom edge shows
// its share of the wear ledger. No backlight is drawn anywhere, because the
// panel has none.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const PEAK_NITS = 1300;

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  pixels: { fill: "#05070a", stroke: "#27313f", text: "#6f8098" },
  drive: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  tcon: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  care: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  scaler: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  input: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  hub: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for non-pixel regions carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  pixels: "#1c2530",
  drive: "#3a3355",
  tcon: "#1d4555",
  care: "#24452e",
  scaler: "#24425e",
  input: "#2f3a4a",
  hub: "#3a2a4a",
  power: "#4a2a24",
};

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
  camera,
  regionLook,
  zoneNits,
  zoneWear,
  leadZone,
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
}) {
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
    <svg
      viewBox={viewBox}
      role="img"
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
        const onLight = painted && light > 55;
        const textFill = onLight
          ? "#0d1420"
          : isSel || isActive
            ? "var(--accent)"
            : style.text;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        return (
          <g
            key={r.id}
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
                  fill={onLight ? "#3a2c10" : "#b08a3a"}
                  fontSize={1.3}
                >
                  wear {Math.round(wear)} nit-h
                </text>
              </>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        TOP — the panel: every pixel its own light
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BOTTOM — drivers and electronics · no backlight
      </text>
    </svg>
  );
}
