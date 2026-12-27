import type { ReactNode } from "react";
import type { ChassisAnatomy, ChassisRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven floorplan renderer: draws whatever regions the backend sends, so
// new arrays are data (anatomy.py), not code — same principle as the GPU app's
// AnatomyView. The `active` set lights regions up during power-on playback.

const MARGIN = 2.5; // chassis outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "vault", "cache", "cpu", "fabric", "io", "power", "cooling", "battery", "management", "board"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying power/activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A live quantity drawn on a region, computed by the page from the trace.
// "spin" is a fan glyph turning at `percent` of full speed; "fill" is a bar
// rising from the region's bottom edge to `fraction` of its height, with a
// label that says what the fraction is a share of.
export type Gauge =
  | { kind: "spin"; percent: number }
  | { kind: "fill"; fraction: number; label: string };

const clamp01 = (v: number) => (Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : 0);

// One full turn takes this long at 100 percent; slower fans take longer.
const FULL_SPEED_TURN_S = 0.6;
const FAN_LABEL_SIZE = 1.3;
// Room kept under each glyph for the percentage label of the still drawing.
const FAN_LABEL_ROOM = 1.6;
const FILL_INSET = 0.35;

// One blade from the hub, as fractions of the radius, turned by `deg`. The
// turn is worked into the coordinates (no transform attribute) so the glyph's
// bounding box stays the shroud circle and the CSS rotation is about the hub.
const BLADE: readonly (readonly [number, number])[] = [
  [0.1, -0.55], [0.75, -0.75], [0.95, -0.1],
  [0.7, 0.08], [0.3, 0.08], [0, 0],
];
function bladePath(r: number, deg: number): string {
  const c = Math.cos((deg * Math.PI) / 180);
  const s = Math.sin((deg * Math.PI) / 180);
  const p = BLADE.map(([x, y]) => `${((x * c - y * s) * r).toFixed(3)} ${((x * s + y * c) * r).toFixed(3)}`);
  return `M0 0C${p[0]} ${p[1]} ${p[2]}C${p[3]} ${p[4]} ${p[5]}Z`;
}

// A three-blade fan. The blades turn by a CSS animation (styles.css) whose
// period is 0.6 s divided by the speed fraction, and stand still at 0. When
// motion is off (prefers-reduced-motion, a paused tour) the animation is
// removed, the blades rest at an angle proportional to the percentage, and
// the percentage is written under the glyph.
function FanGlyph({
  cx,
  cy,
  r,
  percent,
  colour,
  still,
}: {
  cx: number;
  cy: number;
  r: number;
  percent: number;
  colour: string;
  still: boolean;
}) {
  const share = clamp01(percent / 100);
  return (
    <g
      className={still ? "pm-fan pm-fan-still" : "pm-fan"}
      data-percent={Math.round(share * 100)}
      transform={`translate(${cx} ${cy})`}
    >
      <g
        className="pm-fan-blades"
        style={{
          // A three-blade glyph repeats every 120 degrees, so 100 percent
          // (100 degrees) still looks different from 0.
          transform: `rotate(${(share * 100).toFixed(1)}deg)`,
          animationDuration: share > 0 ? `${(FULL_SPEED_TURN_S / share).toFixed(3)}s` : undefined,
          animationPlayState: share > 0 ? undefined : "paused",
        }}
      >
        <circle r={r} fill="none" stroke={colour} strokeWidth={0.18} opacity={0.55} />
        {[0, 120, 240].map((a) => (
          <path key={a} d={bladePath(r, a)} fill={colour} />
        ))}
        <circle r={r * 0.17} fill={colour} />
      </g>
      <text
        className="pm-fan-label"
        y={r + FAN_LABEL_SIZE}
        textAnchor="middle"
        fontSize={FAN_LABEL_SIZE}
        fill={colour}
      >
        {Math.round(share * 100)}%
      </text>
    </g>
  );
}

// How a gauge reads in a region's accessible name and its hover title.
function gaugeName(g: Gauge): string {
  if (g.kind === "spin") return `${Math.round(clamp01(g.percent / 100) * 100)} percent`;
  return `${Math.round(clamp01(g.fraction) * 100)} percent, ${g.label}`;
}

export function ChassisView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  gauges,
  woke,
  gaugesStill,
  wakeFadeMs,
  overlay,
  overlayDescription,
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
  // Live quantities by region id, and the regions that became active on this
  // step (each gets a ring). Both optional; without them the floorplan draws
  // exactly as before.
  gauges?: Record<string, Gauge>;
  woke?: Set<string>;
  // Draw the fans standing still (reduced motion, or a tour that is not
  // playing). The CSS media query does the same on its own.
  gaugesStill?: boolean;
  // The ring fades over this long when the trace is playing; without it the
  // ring stays, so a reader stepping by hand can see what just woke.
  wakeFadeMs?: number;
  // Marks drawn over the regions, in the anatomy's own coordinates (the
  // outline margin is added here), and the name a screen reader gives them
  // (the map's own description stays one element: e2e/keyboard.spec.ts).
  // Both optional; without them the floorplan draws exactly as before.
  overlay?: ReactNode;
  overlayDescription?: string;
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
  // The margin scales with the zoom on both axes (kx, ky), and the box is
  // shifted so the margin sits on both sides of the camera rather than all
  // of it on the right: a zoomed camera stays centred on what it frames, and
  // any camera at the map's aspect keeps the stage's 105 x 61 ratio.
  const kx = camera ? camera.w / anatomy.width : 1;
  const ky = camera ? camera.h / anatomy.height : 1;
  const viewBox = camera
    ? `${camera.x + MARGIN * (1 - kx)} ${camera.y + MARGIN * (1 - ky)} ${
        camera.w + 2 * MARGIN * kx
      } ${camera.h + (2 * MARGIN + 4) * ky}`
    : `0 0 ${W} ${H + 4}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} floorplan`}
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
        // to a rotated label for tall-narrow blocks (drive bay, fan packs),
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
        const regionProps = a11yMap.region(r.id);
        const gauge = gauges?.[r.id];
        const isWoke = woke?.has(r.id) ?? false;
        const ink = isSel || isActive ? "var(--accent)" : style.text;
        // The gauge's value joins the region's accessible name.
        if (gauge) regionProps["aria-label"] = `${regionProps["aria-label"]}, ${gaugeName(gauge)}`;
        // Fan glyphs keep clear of the label: one above and one below a
        // vertical label when there is room, otherwise one in the free area.
        let fans: { cy: number; r: number }[] = [];
        if (gauge?.kind === "spin") {
          const top = ry(r);
          if (showVLabel) {
            const labelLen = len * 0.62 * vSize + 0.8;
            const free = (r.h - labelLen) / 2;
            const rad = Math.min(r.w * 0.36, (free - FAN_LABEL_ROOM) / 2 - 0.3);
            const offset = (free - FAN_LABEL_ROOM) / 2;
            fans =
              rad >= 0.8
                ? [
                    { cy: top + offset, r: rad },
                    { cy: top + r.h - free + offset, r: rad },
                  ]
                : [];
          } else {
            const head = showLabel ? (r.h < 6 ? r.h : 3.6) : 0;
            const room = r.h - head - FAN_LABEL_ROOM;
            const rad = Math.min(r.w * 0.36, room / 2 - 0.3);
            fans = rad >= 0.8 ? [{ cy: top + head + room / 2, r: rad }] : [];
          }
        }
        const fillShare = gauge?.kind === "fill" ? clamp01(gauge.fraction) : 0;
        const fillTop = ry(r) + r.h - FILL_INSET - fillShare * (r.h - 2 * FILL_INSET);
        return (
          <g
            key={r.id}
            {...regionProps}
            className={isActive ? "an-region region-active" : "an-region"}
            style={
              look
                ? {
                    opacity: look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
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
            {gauge && <title>{`${r.label}: ${gaugeName(gauge)}`}</title>}
            {gauge?.kind === "fill" && (
              <g className="pm-psu" data-fraction={fillShare.toFixed(4)}>
                <path
                  className="pm-psu-fill"
                  d={`M${rx(r) + FILL_INSET} ${fillTop}H${rx(r) + r.w - FILL_INSET}V${
                    ry(r) + r.h - FILL_INSET
                  }H${rx(r) + FILL_INSET}Z`}
                  fill={KIND_ACTIVE_FILL[r.kind]}
                />
                <path
                  className="pm-psu-level"
                  d={`M${rx(r) + FILL_INSET} ${fillTop}H${rx(r) + r.w - FILL_INSET}`}
                  fill="none"
                  stroke={isSel || isActive ? "var(--accent)" : style.stroke}
                  strokeWidth={0.3}
                />
              </g>
            )}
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
            {gauge?.kind === "spin" &&
              fans.map((f, i) => (
                <FanGlyph
                  key={i}
                  cx={rx(r) + r.w / 2}
                  cy={f.cy}
                  r={f.r}
                  percent={gauge.percent}
                  colour={ink}
                  still={gaugesStill ?? false}
                />
              ))}
            {isWoke && (
              <rect
                className={wakeFadeMs ? "pm-wake pm-wake-fade" : "pm-wake"}
                x={rx(r) - 0.5}
                y={ry(r) - 0.5}
                width={r.w + 1}
                height={r.h + 1}
                rx={1.1}
                fill="none"
                stroke="var(--accent)"
                strokeWidth={0.4}
                style={wakeFadeMs ? { animationDuration: `${Math.round(wakeFadeMs)}ms` } : undefined}
              />
            )}
          </g>
        );
      })}
      {overlay && (
        <g
          className="pm-pair"
          transform={`translate(${MARGIN} ${MARGIN})`}
          {...(overlayDescription ? { role: "img", "aria-label": overlayDescription } : {})}
        >
          {overlay}
        </g>
      )}
      {/* Orientation: DME / drive end vs director / cabling end. */}
      <text
        x={MARGIN}
        y={H + 2.6}
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FRONT — NVMe drive enclosure (DME)
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — directors &amp; front-end I/O
      </text>
    </svg>
    </MapFrame>
  );
}
