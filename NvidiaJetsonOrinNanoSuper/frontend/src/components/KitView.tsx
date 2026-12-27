import type { KitAnatomy, KitRegion, ModeState, PowerMode, RegionKind } from "../types";
import { FAMILY_COLOURS, MapFrame, familyOf, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { clockBars, formatMhz, formatWatts, wattBucket } from "../kitGlyphs";
import type { ClockColumn, WattBucket, WattColumn } from "../kitGlyphs";

// Data-driven map renderer: draws whatever regions the backend sends, so
// the layout is data (anatomy.py), not code. The zone outlines are derived
// from each region's `zone` field: one around the software regions, one
// around all the hardware (the carrier board), and one around the module
// inside it. The `active` set lights regions up during playback, and the
// dashed line is derived from it and from region kinds: whenever a
// power-mode row is lit, a line runs from that row across the gap to the
// module, because a row is a set of caps on the silicon and nothing else.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  software: "SOFTWARE",
  carrier: "CARRIER BOARD",
  module: "ORIN NANO 8GB MODULE",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["os", "mode", "governor", "cpu", "gpu", "memory", "regulator", "storage", "cooling", "power", "io"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The two layers drawn only when the step is passed in (`state` and `modes`):
// three clock bars inside each power-mode row, and the module's watts stacked
// in a bucket whose rim is the row's budget. The arithmetic is in
// kitGlyphs.ts; these are the colours and the geometry.
//
// Colours are the shared palette's, by the kind of the block each column
// belongs to. CPU and GPU are one family (compute), so the CPU takes that
// family's light tone and the GPU its base tone; the SoC's remaining rails
// take the power-management block's colour.
const COLUMN_COLOUR: Record<WattColumn, string> = {
  cpu: FAMILY_COLOURS[familyOf("cpu")].text,
  gpu: FAMILY_COLOURS[familyOf("gpu")].base,
  memory: FAMILY_COLOURS[familyOf("memory")].base,
  soc: FAMILY_COLOURS[familyOf("regulator")].base,
};
const COLUMN_NAME: Record<WattColumn, string> = {
  cpu: "CPU",
  gpu: "GPU",
  memory: "memory",
  soc: "SoC",
};
const CLOCK_LABEL: Record<ClockColumn, string> = { cpu: "CPU", gpu: "GPU", memory: "MEM" };
// Bar labels sit on a mode row's own fill, lit or at rest, so they take the
// mode kind's two text tones and the dimming of an unlit row is on its bars.
const GLYPH_TEXT = FAMILY_COLOURS[familyOf("mode")].base;
const GLYPH_TEXT_LIT = FAMILY_COLOURS[familyOf("mode")].text;
const GLYPH_MUTED = "#8494aa";
const GLYPH_TRACK = "#34465e";
const GLYPH_GROUND = "#0d1420";
const HATCH_ID = "kit-headroom-hatch";

// Clock bars, in the anatomy's units, measured from a mode row's corner.
const BAR_X = 3.7; // where the bars start, after the column label
const BAR_LEN = 11.6; // the length of the largest cap in the table
const BAR_Y = 3.5; // below the row's own label
const BAR_PITCH = 1.08;
const BAR_H = 0.72;
const UNLIT_OPACITY = 0.45;

// The watt bucket stands in the gap to the right of the module.
const BUCKET_GAP = 0.95;
const BUCKET_W = 2.4;

type Box = { x0: number; y0: number; x1: number; y1: number };

function boxOf(regions: KitRegion[]): Box | null {
  if (regions.length === 0) return null;
  return {
    x0: Math.min(...regions.map((r) => r.x)),
    y0: Math.min(...regions.map((r) => r.y)),
    x1: Math.max(...regions.map((r) => r.x + r.w)),
    y1: Math.max(...regions.map((r) => r.y + r.h)),
  };
}

// Outlines, outermost first: software, then the carrier (which holds every
// hardware region), then the module inside it.
function tileBoxes(regions: KitRegion[]): [string, Box, number][] {
  const out: [string, Box, number][] = [];
  const software = boxOf(regions.filter((r) => r.zone === "software"));
  const carrier = boxOf(regions.filter((r) => r.zone !== "software"));
  const module = boxOf(regions.filter((r) => r.zone === "module"));
  if (software) out.push(["software", software, TILE_PAD]);
  if (carrier) out.push(["carrier", carrier, TILE_PAD]);
  if (module) out.push(["module", module, TILE_PAD * 0.55]);
  return out;
}

export function KitView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
  modes,
}: {
  anatomy: KitAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The step being shown and the mode table. With both, the map also draws
  // each row's clock caps as bars and the module's watts against the row's
  // budget. Without them it draws exactly what it drew before.
  state?: ModeState | null;
  modes?: PowerMode[];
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
  const rx = (r: KitRegion) => r.x + MARGIN;
  const ry = (r: KitRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const glyphs = state && modes && modes.length > 0 ? { state, modes } : null;
  const clockRows = glyphs
    ? clockBars(glyphs.modes, glyphs.state.powered ? glyphs.state.powerMode : null)
    : [];
  let bucket: WattBucket | null = null;
  if (glyphs) {
    try {
      bucket = wattBucket(glyphs.state);
    } catch (e) {
      // A step whose columns do not add up gets no bucket, and says why.
      console.error(e);
    }
  }
  const moduleBox = glyphs ? boxOf(anatomy.regions.filter((r) => r.zone === "module")) : null;
  // The bucket's scale: the module's full height is the largest budget any
  // drawn row has (25 W), so a 15 W rim sits lower on the same scale.
  const fullWatts = Math.max(0, ...clockRows.map((row) => row.budgetWatts ?? 0));

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: the power-mode table and nvpmodel on the software side, and the carrier board and module on the hardware side`}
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
      {tileBoxes(anatomy.regions).map(([tile, b, pad]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - pad}
            y={b.y0 + MARGIN - pad}
            width={b.x1 - b.x0 + 2 * pad}
            height={b.y1 - b.y0 + 2 * pad}
            rx={1.2}
            fill={tile === "module" ? "#152033" : "#111a28"}
            stroke={tile === "module" ? "#4a5f7e" : "#34465e"}
            strokeWidth={0.3}
            strokeDasharray={tile === "module" ? undefined : "1 0.6"}
          />
          {(
            <text
              x={b.x0 + MARGIN - pad + 0.6}
              y={b.y0 + MARGIN - pad - 0.4}
              fill="#8494aa"
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {ZONE_LABEL[tile] ?? tile.toUpperCase()}
            </text>
          )}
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
      {clockRows.map((row) => {
        const r = anatomy.regions.find((x) => x.id === row.regionId);
        if (!r) return null;
        const caps = row.bars
          .map((b) => `${COLUMN_NAME[b.column]} ${formatMhz(b.mhz)} MHz`)
          .join(", ");
        return (
          <g
            key={row.id}
            className={row.lit ? "clock-bars clock-bars-lit" : "clock-bars clock-bars-unlit"}
            data-mode={row.regionId}
            role="img"
            aria-label={`${r.label}${row.lit ? ", in force" : ""}: clock caps ${caps}; ${
              row.budgetWatts === null ? "no module budget" : `module budget ${row.budgetLabel}`
            }`}
            pointerEvents="none"
          >
            {row.budgetWatts === null && (
              <text
                className="clock-budget"
                x={rx(r) + r.w - 0.7}
                y={ry(r) + 1.5}
                textAnchor="end"
                fill={row.lit ? GLYPH_TEXT_LIT : GLYPH_TEXT}
                fontSize={0.95}
              >
                {row.budgetLabel}
              </text>
            )}
            {row.bars.map((b, i) => {
              const y = ry(r) + BAR_Y + i * BAR_PITCH;
              return (
                <g key={b.column}>
                  <text
                    x={rx(r) + 0.9}
                    y={y + BAR_H - 0.02}
                    fill={row.lit ? GLYPH_TEXT_LIT : GLYPH_TEXT}
                    fontSize={0.95}
                  >
                    {CLOCK_LABEL[b.column]}
                  </text>
                  <rect
                    x={rx(r) + BAR_X}
                    y={y}
                    width={BAR_LEN}
                    height={BAR_H}
                    fill={GLYPH_GROUND}
                    stroke={GLYPH_TRACK}
                    strokeWidth={0.1}
                  />
                  <rect
                    className={`clock-bar clock-bar-${b.column}`}
                    data-mhz={b.mhz}
                    x={rx(r) + BAR_X}
                    y={y}
                    width={BAR_LEN * b.fraction}
                    height={BAR_H}
                    fill={COLUMN_COLOUR[b.column]}
                    opacity={row.lit ? 1 : UNLIT_OPACITY}
                  />
                  <text
                    x={rx(r) + BAR_X + BAR_LEN + 0.5}
                    y={y + BAR_H - 0.02}
                    fill={row.lit ? GLYPH_TEXT_LIT : GLYPH_TEXT}
                    fontSize={0.95}
                  >
                    {formatMhz(b.mhz)} MHz
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
      {bucket && moduleBox && fullWatts > 0 && (() => {
        const unit = (moduleBox.y1 - moduleBox.y0) / fullWatts;
        const x = moduleBox.x1 + MARGIN + BUCKET_GAP;
        const floor = moduleBox.y1 + MARGIN;
        const rimY = floor - bucket.rim * unit;
        const fillY = floor - bucket.moduleWatts * unit;
        const rim = `${formatWatts(bucket.rim)} W`;
        return (
          <g
            className="watt-bucket"
            data-budget={formatWatts(bucket.rim)}
            role="img"
            aria-label={`Module draw ${bucket.moduleWatts.toFixed(1)} W of a ${rim} budget, headroom ${bucket.headroom.toFixed(1)} W: ${bucket.segments
              .map((s) => `${COLUMN_NAME[s.column]} ${s.watts.toFixed(1)} W`)
              .join(", ")}. The split between the four is illustrative.`}
            pointerEvents="none"
          >
            <defs>
              <pattern
                id={HATCH_ID}
                width={0.6}
                height={0.6}
                patternUnits="userSpaceOnUse"
                patternTransform="rotate(45)"
              >
                <rect width={0.6} height={0.6} fill={GLYPH_GROUND} />
                <rect width={0.22} height={0.6} fill={GLYPH_MUTED} />
              </pattern>
            </defs>
            {/* The full scale, so a lower rim reads as lower. */}
            <rect
              x={x}
              y={floor - fullWatts * unit}
              width={BUCKET_W}
              height={fullWatts * unit}
              fill="none"
              stroke={GLYPH_TRACK}
              strokeWidth={0.15}
              strokeDasharray="0.5 0.5"
            />
            <rect
              x={x}
              y={rimY}
              width={BUCKET_W}
              height={bucket.rim * unit}
              fill={GLYPH_GROUND}
              stroke={GLYPH_MUTED}
              strokeWidth={0.2}
            />
            {bucket.headroom > 0 && (
              <rect
                className="bucket-headroom"
                data-watts={bucket.headroom.toFixed(1)}
                x={x}
                y={rimY}
                width={BUCKET_W}
                height={fillY - rimY}
                fill={`url(#${HATCH_ID})`}
                stroke={GLYPH_MUTED}
                strokeWidth={0.2}
              />
            )}
            {bucket.segments.map((s) => (
              <rect
                key={s.column}
                className={`bucket-segment bucket-segment-${s.column}`}
                data-watts={s.watts.toFixed(1)}
                x={x}
                y={floor - (s.from + s.watts) * unit}
                width={BUCKET_W}
                height={s.watts * unit}
                fill={COLUMN_COLOUR[s.column]}
                stroke={GLYPH_GROUND}
                strokeWidth={0.12}
              />
            ))}
            {/* The rim: the row's budget. A thin rect, so it has a box. */}
            <rect
              className="bucket-rim"
              x={x - 0.5}
              y={rimY - 0.2}
              width={BUCKET_W + 1}
              height={0.4}
              fill="var(--accent)"
            />
            <text
              className="bucket-rim-label"
              x={x + BUCKET_W / 2}
              y={rimY - 0.75}
              textAnchor="middle"
              fill="var(--accent)"
              fontSize={1.15}
            >
              {rim}
            </text>
            <text
              className="bucket-total"
              x={x + BUCKET_W}
              y={floor + 2}
              textAnchor="end"
              fill={GLYPH_TEXT_LIT}
              fontSize={1.05}
            >
              {`module ${bucket.moduleWatts.toFixed(1)} of ${rim} · headroom ${bucket.headroom.toFixed(1)} W`}
            </text>
            <text
              className="bucket-split"
              x={x + BUCKET_W}
              y={floor + 3.4}
              textAnchor="end"
              fill={GLYPH_MUTED}
              fontSize={1.05}
            >
              {bucket.segments.map((s, i) => (
                <tspan key={s.column} fill={COLUMN_COLOUR[s.column]}>
                  {`${i > 0 ? " · " : ""}${COLUMN_NAME[s.column]} ${s.watts.toFixed(1)}`}
                </tspan>
              ))}
              {" W · split illustrative"}
            </text>
          </g>
        );
      })()}
      {(() => {
        const row = anatomy.regions.find(
          (r) => r.kind === "mode" && (active?.has(r.id) ?? false),
        );
        const module = boxOf(anatomy.regions.filter((r) => r.zone === "module"));
        if (!row || !module) return null;
        const x1 = row.x + MARGIN + row.w;
        const y1 = row.y + MARGIN + row.h / 2;
        const x2 = module.x0 + MARGIN - TILE_PAD * 0.55;
        const y2 = Math.min(Math.max(y1, module.y0 + MARGIN + 2), module.y1 + MARGIN - 2);
        return (
          <g className="power-path" pointerEvents="none">
            <line
              x1={x1}
              y1={y1}
              x2={x2 - 1.5}
              y2={y2}
              stroke="var(--accent)"
              strokeWidth={0.45}
              strokeDasharray="0.9 0.7"
            />
            <path d={`M ${x2} ${y2} l -1.6 -1 v 2 z`} fill="var(--accent)" />
            <text
              x={(x1 + x2) / 2}
              y={Math.min(y1, y2) - 1.1}
              textAnchor="middle"
              fill="var(--accent)"
              fontSize={1.3}
              letterSpacing={0.15}
            >
              clock caps
            </text>
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SOFTWARE — what the Super update changed
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        HARDWARE — what it did not
      </text>
    </svg>
    </MapFrame>
  );
}
