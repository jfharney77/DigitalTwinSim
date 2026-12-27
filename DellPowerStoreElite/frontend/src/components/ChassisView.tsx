import type { ChassisAnatomy, ChassisRegion, JoinState, RegionKind } from "../types";
import { bayFills, floorStrip, hostArrows, stripLayout } from "../chassisGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven chassis floorplan renderer: draws whatever regions the backend
// sends, so new appliances are data (anatomy.py), not code — same principle
// as the GPU app's AnatomyView. The `active` set lights regions up during
// the power-on trace playback.

const MARGIN = 2.5; // chassis outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "nvram", "cpu", "memory", "io", "power", "cooling", "battery", "management", "board"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying power/activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The data-and-door layers (DCI-160) sit on the diagram's dark panel.
const GLYPH_HOLLOW = "#0d1420";
const GLYPH_MUTED = "#8494aa";

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
  baselineIops,
}: {
  anatomy: ChassisAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here), and a per-region layer look — ghost opacity plus an explode
  // offset. Both optional; without them the floorplan draws as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace step to draw the data-and-door layers from: a gauge in each
  // drive bay, the host path, and the served-IOPS strip against the baseline
  // (the first step's IOPS). Without it none of that is drawn.
  state?: JoinState | null;
  baselineIops?: number;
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
  // Region coords are chassis-relative; shift them inside the outline.
  const rx = (r: ChassisRegion) => r.x + MARGIN;
  const ry = (r: ChassisRegion) => r.y + MARGIN;
  // The full view is W x (H + 4): the outline plus the orientation labels.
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
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks (drive slots, fan packs),
        // else tooltip only. 0.62 ≈ glyph advance per unit font.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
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
      {state && (
        <DataDoorLayers
          anatomy={anatomy}
          state={state}
          baselineIops={baselineIops ?? state.iopsThousands}
          onSelect={onSelect}
        />
      )}
      {/* Orientation: drive bay / bezel end vs node canister / cabling end. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FRONT — NVMe drive bay
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — node canisters &amp; I/O
      </text>
    </svg>
    </MapFrame>
  );
}

// Where the data lives and which door the hosts use, drawn over the regions
// from one trace step. Layout comes from chassisGlyphs.ts. Only the bay
// gauges take the pointer (their tooltip states the constant-rate
// assumption); a click on one selects its bay.
function DataDoorLayers({
  anatomy,
  state,
  baselineIops,
  onSelect,
}: {
  anatomy: ChassisAnatomy;
  state: JoinState;
  baselineIops: number;
  onSelect?: (id: string | null) => void;
}) {
  const M = MARGIN;
  const bays = bayFills(state, anatomy);
  const hosts = hostArrows(state, anatomy);
  const strip = floorStrip(state.iopsThousands, baselineIops);
  const at = stripLayout(anatomy);
  const store = KIND_STYLE.storage;
  const io = KIND_STYLE.io;
  const HEAD = 0.8; // arrowhead length and half-width, anatomy units
  const tickX = at ? at.bar.x + at.bar.w * strip.tick : 0;
  const downtimeOk = state.downtimeSeconds === 0;
  return (
    <g className="data-door">
      {bays.map((b) => (
        <g
          key={b.side}
          className={`bay-gauge bay-gauge-${b.side}`}
          data-pct={b.pct}
          onClick={(e) => {
            e.stopPropagation();
            onSelect?.(b.regionId);
          }}
        >
          <title>{b.title}</title>
          <rect
            className="bay-track"
            x={b.track.x + M}
            y={b.track.y + M}
            width={b.track.w}
            height={b.track.h}
            rx={0.3}
            fill={GLYPH_HOLLOW}
            stroke={store.stroke}
            strokeWidth={0.2}
          />
          {b.fill.h > 0 && (
            <rect
              className="bay-fill"
              x={b.fill.x + M}
              y={b.fill.y + M}
              width={b.fill.w}
              height={b.fill.h}
              rx={0.3}
              fill={store.text}
            />
          )}
          <text
            className="bay-caption"
            x={b.captionAt.x + M}
            y={b.captionAt.y + M}
            fill={store.text}
            fontSize={1.3}
          >
            {b.caption}
          </text>
          {b.repurposed && (
            <text
              className="bay-repurposed"
              x={b.repurposedAt.x + M}
              y={b.repurposedAt.y + M}
              fill={GLYPH_MUTED}
              fontSize={1.3}
            >
              repurposed
            </text>
          )}
        </g>
      ))}
      {hosts && (
        <g className="host-paths" pointerEvents="none">
          <rect
            className="host-tab"
            x={hosts.tab.x + M}
            y={hosts.tab.y + M}
            width={hosts.tab.w}
            height={hosts.tab.h}
            rx={0.6}
            fill={GLYPH_HOLLOW}
            stroke={io.text}
            strokeWidth={0.3}
          />
          <text
            x={hosts.tab.x + hosts.tab.w / 2 + M}
            y={hosts.tab.y + hosts.tab.h / 2 + 0.55 + M}
            textAnchor="middle"
            fill={io.text}
            fontSize={1.5}
            letterSpacing={0.12}
          >
            hosts
          </text>
          {hosts.arrows.map((a) => {
            const standby = a.mode === "standby";
            return (
              <g
                key={a.target}
                className={`host-arrow host-arrow-${a.mode} host-arrow-${a.target}`}
              >
                <path
                  d={a.points
                    .map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x + M} ${y + M}`)
                    .join(" ")}
                  fill="none"
                  stroke={io.text}
                  strokeWidth={standby ? 0.25 : 0.4}
                  strokeDasharray={standby ? "0.9 0.7" : undefined}
                  strokeLinejoin="round"
                />
                {a.heads.map((h) => {
                  // The head's base sits on the path; its tip touches the ports.
                  const base = a.points[a.points.length - 1][1];
                  const tip = h.dir === "up" ? Math.min(h.y, base - HEAD) : Math.max(h.y, base + HEAD);
                  return (
                    <path
                      key={h.dir}
                      d={`M ${h.x - HEAD + M} ${base + M} L ${h.x + M} ${tip + M} L ${h.x + HEAD + M} ${base + M} Z`}
                      fill={standby ? GLYPH_HOLLOW : io.text}
                      stroke={io.text}
                      strokeWidth={0.2}
                      strokeLinejoin="round"
                    />
                  );
                })}
                <text
                  className="host-arrow-label"
                  x={a.labelAt.x + M}
                  y={a.labelAt.y + M}
                  fill={standby ? GLYPH_MUTED : io.text}
                  fontSize={1.3}
                >
                  {a.label}
                </text>
              </g>
            );
          })}
        </g>
      )}
      {at && (
        <g
          className={`floor-strip${strip.overflow ? " floor-strip-over" : ""}`}
          pointerEvents="none"
        >
          <text
            className="floor-strip-caption"
            x={at.captionX + M}
            y={at.textY + M}
            textAnchor="end"
            fill={io.text}
            fontSize={1.3}
          >
            {`served ${strip.pctLabel}`}
          </text>
          <rect
            x={at.bar.x + M}
            y={at.bar.y + M}
            width={at.bar.w}
            height={at.bar.h}
            fill={GLYPH_HOLLOW}
            stroke={io.stroke}
            strokeWidth={0.2}
          />
          <rect
            className="floor-strip-fill"
            x={at.bar.x + M}
            y={at.bar.y + M}
            width={at.bar.w * strip.fill}
            height={at.bar.h}
            fill={io.text}
          />
          <rect
            className="floor-strip-tick"
            x={tickX - 0.2 + M}
            y={at.bar.y - 0.4 + M}
            width={0.4}
            height={at.bar.h + 0.8}
            fill="var(--dell-warning)"
            stroke={GLYPH_HOLLOW}
            strokeWidth={0.1}
          />
          <text
            x={tickX + M}
            y={at.tickLabelY + M}
            textAnchor="middle"
            fill={GLYPH_MUTED}
            fontSize={1.1}
          >
            {`${Math.round(strip.tick * 100)} % floor`}
          </text>
          {strip.overflow && (
            <>
              <rect
                className="floor-strip-extension"
                x={at.extension.x + M}
                y={at.extension.y + M}
                width={at.extension.w}
                height={at.extension.h}
                fill={io.text}
              />
              <text
                className="floor-strip-overflow"
                x={at.overflowLabelX + M}
                y={at.textY + M}
                fill={io.text}
                fontSize={1.3}
              >
                {strip.overflow}
              </text>
            </>
          )}
          <text
            className="floor-strip-seal"
            x={at.sealX + M}
            y={at.textY + M}
            textAnchor="end"
            fill={downtimeOk ? io.text : "var(--dell-error)"}
            fontSize={1.3}
          >
            {`downtime ${state.downtimeSeconds} s`}
          </text>
        </g>
      )}
    </g>
  );
}
