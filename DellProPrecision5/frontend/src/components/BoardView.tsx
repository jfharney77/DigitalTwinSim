import type { LaptopAnatomy, BoardRegion, RegionKind, UpgradeState } from "../types";
import { attachMarks, lensTag, memoryBars, retireSet, type Bar } from "../ledgerGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven service-view renderer: draws whatever regions the backend
// sends, so the laptop is data (anatomy.py), not code — same principle as the
// other twins' map views. The `active` set lights regions during playback.
// The mainboard outline is derived from each region's `attach` field (the
// soldered parts and the module mounted among them), and `memoryOut` draws
// the module's slot empty while the trace has no module installed.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cpu", "connector", "memory", "gpu", "gpumemory", "storage", "power", "cooling", "battery", "cover"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// DCI-176: the strip under the map for the memory bars, in anatomy units.
const BAR_STRIP = 8;
const BAR_X = 22; // where the bars start, right of their labels
const BAR_FILL: Record<Bar["id"], string> = {
  installed: KIND_STYLE.memory.stroke,
  usable: "var(--accent)",
  paged: KIND_STYLE.storage.stroke, // the paged gigabytes live on the SSD
};

// The mainboard, derived from the data: the bounding box of every soldered
// part, which by construction (and by test) contains the module too.
function boardOutline(anatomy: LaptopAnatomy) {
  const on = anatomy.regions.filter((r) => r.attach === "soldered");
  if (on.length === 0) return null;
  const x0 = Math.min(...on.map((r) => r.x));
  const y0 = Math.min(...on.map((r) => r.y));
  const x1 = Math.max(...on.map((r) => r.x + r.w));
  const y1 = Math.max(...on.map((r) => r.y + r.h));
  const pad = 1.6;
  return { x: x0 - pad, y: y0 - pad, w: x1 - x0 + 2 * pad, h: y1 - y0 + 2 * pad };
}

export function BoardView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  memoryOut,
  lens,
  upgrade,
}: {
  anatomy: LaptopAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // True while the trace has no module installed: the slot is drawn empty.
  memoryOut?: boolean;
  // DCI-176: attachment marks on every part, and a hatched "leaves with it"
  // set for the selected one.
  lens?: boolean;
  // The current step, for the installed / usable / paged bars under the map.
  upgrade?: UpgradeState;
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
  const rx = (r: BoardRegion) => r.x + MARGIN;
  const ry = (r: BoardRegion) => r.y + MARGIN;
  const board = boardOutline(anatomy);
  const leaving = lens && selected ? retireSet(anatomy, selected) : null;
  const strip = upgrade ? BAR_STRIP : 0;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4 + strip) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4 + strip}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} service view`}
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
      {lens && (
        <defs>
          <pattern id="leaves-hatch" width={1.4} height={1.4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width={0.45} height={1.4} fill="var(--accent)" fillOpacity={0.35} />
          </pattern>
        </defs>
      )}
      {board && (
        <g pointerEvents="none">
          <rect
            x={board.x + MARGIN}
            y={board.y + MARGIN}
            width={board.w}
            height={board.h}
            rx={1}
            fill="#101c16"
            stroke="#2c4a38"
            strokeWidth={0.3}
          />
          <text
            x={board.x + MARGIN + 0.8}
            y={board.y + board.h + MARGIN - 0.7}
            fill="#7fb592"
            fontSize={1.4}
            letterSpacing={0.3}
          >
            MAINBOARD
          </text>
        </g>
      )}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const empty = !!memoryOut && r.kind === "memory";
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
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
              fill={empty ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={empty ? "1.2 0.8" : undefined}
            />
            {empty && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + 2.4}
                textAnchor="middle"
                fill="var(--accent)"
                fontSize={1.15}
                letterSpacing={0.1}
              >
                slot empty — module out
              </text>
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
          </g>
        );
      })}
      {/* DCI-176: how each part is held. Hidden where a part is too small for
          its label, and hatched over the set that leaves with the selection. */}
      {lens &&
        anatomy.regions.map((r) => {
          const len = r.label.length || 1;
          const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
          const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
          const labelled = (r.h > 3.4 && hSize >= 1.05) || (r.w >= 3 && vSize >= 1.05);
          const look = regionLook?.(r.id);
          return (
            <g key={`lens-${r.id}`} pointerEvents="none" opacity={look?.opacity}>
              {leaving?.parts.includes(r.id) && (
                <rect
                  data-leaves={r.id}
                  x={rx(r)}
                  y={ry(r)}
                  width={r.w}
                  height={r.h}
                  rx={0.8}
                  fill="url(#leaves-hatch)"
                  stroke="var(--accent)"
                  strokeWidth={0.4}
                />
              )}
              {labelled &&
                attachMarks(r).map((m, i) =>
                  m.kind === "tab" ? (
                    <rect key={i} x={m.x + MARGIN} y={m.y + MARGIN} width={m.w} height={m.h} rx={0.2} fill="#8494aa" />
                  ) : m.kind === "screw" ? (
                    <g key={i}>
                      <circle cx={m.cx + MARGIN} cy={m.cy + MARGIN} r={m.r} fill="#0d1420" stroke="#cdd6e3" strokeWidth={0.2} />
                      <path
                        d={`M${m.cx + MARGIN - 0.35},${m.cy + MARGIN}h0.7M${m.cx + MARGIN},${m.cy + MARGIN - 0.35}v0.7`}
                        stroke="#cdd6e3"
                        strokeWidth={0.18}
                      />
                    </g>
                  ) : (
                    <circle key={i} cx={m.cx + MARGIN} cy={m.cy + MARGIN} r={m.r} fill="#cdd6e3" />
                  ),
                )}
            </g>
          );
        })}
      {leaving?.mainboard && board && (
        <g pointerEvents="none" data-leaves="mainboard">
          <rect
            x={board.x + MARGIN}
            y={board.y + MARGIN}
            width={board.w}
            height={board.h}
            rx={1}
            fill="none"
            stroke="url(#leaves-hatch)"
            strokeWidth={1.8}
          />
          <rect
            x={board.x + MARGIN}
            y={board.y + MARGIN}
            width={board.w}
            height={board.h}
            rx={1}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={0.3}
            strokeDasharray="1.4 0.8"
          />
        </g>
      )}
      {/* Orientation: what stays, and what unscrews. With a part selected
          under the lens, the same band says what leaves with it. */}
      {leaving ? (
        <text x={W / 2} y={H + 2.6} textAnchor="middle" fill="#8494aa" fontSize={1.9} letterSpacing={0.2}>
          {`${anatomy.regions.find((r) => r.id === selected)?.label ?? ""}: ${lensTag(leaving)}`}
        </text>
      ) : (
        <>
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        MAINBOARD — soldered parts leave only with the board
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        LPCAMM2 — the memory unscrews
      </text>
        </>
      )}
      {upgrade && (
        <g className="memory-bars" pointerEvents="none">
          {memoryBars(upgrade).map((b, i) => {
            const y = H + 4.4 + i * 2.5;
            const full = W - MARGIN - BAR_X;
            return (
              <g key={b.id}>
                <text x={MARGIN} y={y + 1.5} fill="#8494aa" fontSize={1.6}>
                  {b.label}
                </text>
                <rect x={BAR_X} y={y} width={full} height={1.9} rx={0.4} fill="none" stroke="#3a4a60" strokeWidth={0.2} />
                {b.share > 0 && (
                  <rect data-bar={b.id} x={BAR_X} y={y} width={full * b.share} height={1.9} rx={0.4} fill={BAR_FILL[b.id]} />
                )}
              </g>
            );
          })}
        </g>
      )}
    </svg>
    </MapFrame>
  );
}
