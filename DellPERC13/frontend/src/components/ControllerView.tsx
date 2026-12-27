import { useId } from "react";
import type {
  ControllerAnatomy,
  ControllerRegion,
  EnergyBudget,
  RegionKind,
  WriteState,
} from "../types";
import {
  count,
  joules,
  ledgerSegments,
  packGauge,
  parityNote,
  saveStroke,
} from "../controllerGlyphs";
import type { LedgerKey } from "../controllerGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block map: draws whatever regions the backend sends, so the
// layout is data (anatomy.py), not code. The controller's outline is derived
// from each region's `zone` field, and the connectors are derived from region
// *kinds*: the data path from the host across the link, through the
// RAID-on-chip and the backplane to the drives; the cache above the chip; the
// save path from cache to flash; and the two power feeds. A connector is drawn
// heavy only while both of its ends are lit, so the save path appears exactly
// when the trace takes it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  controller: "PERC H975i",
};

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["host", "management", "power", "link", "roc", "cache", "flash", "energy", "backplane", "drive"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

type PathKind = "data" | "power" | "save" | "sideband";

// Which kinds are wired to which.
const EDGES: { from: RegionKind; to: RegionKind; path: PathKind }[] = [
  { from: "host", to: "link", path: "data" },
  { from: "link", to: "roc", path: "data" },
  { from: "roc", to: "cache", path: "data" },
  { from: "roc", to: "backplane", path: "data" },
  { from: "backplane", to: "drive", path: "data" },
  { from: "cache", to: "flash", path: "save" },
  { from: "power", to: "roc", path: "power" },
  { from: "energy", to: "roc", path: "power" },
  { from: "management", to: "roc", path: "sideband" },
];

const EDGE_COLOR: Record<PathKind, string> = {
  data: "#8f8fe0",
  power: "#c98a4f",
  save: "#5ab585",
  sideband: "#8a9ab5",
};

// DCI-116: what a trace step adds to the map. The pack gauge takes its two
// fills from the energy region's own family (rest stroke, lit text); the
// ledger uses the family colour of where the writes are, and the save path's
// green for flash, so the stroke on the connector and the segment it fills
// read as one thing (drives and flash share a family, and must not share a
// segment colour).
const INK = "#e8eef7";
const INK_SOFT = "#c9d3e0";
const INK_MUTED = "#8494aa";
const FRAME_FILL = "#0d1420";
const SAVE_STROKE = "#8ff0b8";
const LEDGER_COLOR: Record<LedgerKey, string> = {
  drives: "#e3c24c",
  cache: "#a76ff6",
  flash: EDGE_COLOR.save,
  lost: "#f25751",
};
const LEDGER_LABEL: Record<LedgerKey, string> = {
  drives: "on drives",
  cache: "in cache",
  flash: "in flash",
  lost: "lost",
};
const LEDGER_X = 18.5; // left end of the bar, in the anatomy's own units
const LEDGER_W = 50; // its length at the trace's largest acknowledged count
const LEDGER_H = 1.5;

function connectors(regions: ControllerRegion[]) {
  const out: { a: ControllerRegion; b: ControllerRegion; path: PathKind }[] = [];
  for (const e of EDGES) {
    for (const a of regions.filter((r) => r.kind === e.from)) {
      for (const b of regions.filter((r) => r.kind === e.to)) {
        out.push({ a, b, path: e.path });
      }
    }
  }
  return out;
}

// Join two boxes edge to edge: vertically when one sits above the other and
// they share a span of x, otherwise along the horizontal axis.
function ends(a: ControllerRegion, b: ControllerRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const x0 = Math.max(a.x, b.x);
  const x1 = Math.min(a.x + a.w, b.x + b.w);
  if (x1 - x0 > 1) {
    const [t, u] = a.y <= b.y ? [a, b] : [b, a];
    const x = (x0 + x1) / 2;
    return { x1: x, y1: t.y + t.h, x2: x, y2: u.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: ControllerRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "controller") continue;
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

export function ControllerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  state,
  energy,
  maxAcked,
}: {
  anatomy: ControllerAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace step being shown, its energy budget and the trace's largest
  // acknowledged count. All optional: without them (the anatomy page) the map
  // draws as a plain block map.
  state?: WriteState | null;
  energy?: EnergyBudget | null;
  maxAcked?: number;
}) {
  const hatchId = `pack-spent-${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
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
  const rx = (r: ControllerRegion) => r.x + MARGIN;
  const ry = (r: ControllerRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // An overlay moves and fades with the region it is drawn on (the tour peel).
  const lookStyle = (id: string) => {
    const look = regionLook?.(id);
    return look
      ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
      : undefined;
  };
  const energyRegion = anatomy.regions.find((r) => r.kind === "energy");
  const cacheRegion = anatomy.regions.find((r) => r.kind === "cache");
  const flashRegion = anatomy.regions.find((r) => r.kind === "flash");
  const gauge = state && energy && energyRegion ? packGauge(state, energy) : null;
  const saved = state ? saveStroke(state) : 0;
  const parity = state ? parityNote(state) : null;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} block map`}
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
      {zoneBoxes(anatomy.regions).map(([zone, b]) => (
        <g key={zone} className="zone-outline">
          <rect
            x={b.x0 + MARGIN - ZONE_PAD}
            y={b.y0 + MARGIN - ZONE_PAD}
            width={b.x1 - b.x0 + 2 * ZONE_PAD}
            height={b.y1 - b.y0 + 2 * ZONE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - ZONE_PAD + 0.6}
            y={b.y0 + MARGIN - ZONE_PAD - 0.4}
            fill="#8494aa"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[zone] ?? zone.toUpperCase()}
          </text>
        </g>
      ))}
      {connectors(anatomy.regions).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "path-link path-link-live" : "path-link"}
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
      {saved > 0 && cacheRegion && flashRegion && (() => {
        // The save, drawn on the cache-to-flash connector from the cache end.
        const p = ends(cacheRegion, flashRegion);
        const cx = cacheRegion.x + cacheRegion.w / 2;
        const cy = cacheRegion.y + cacheRegion.h / 2;
        const fromFirst =
          Math.hypot(p.x1 - cx, p.y1 - cy) <= Math.hypot(p.x2 - cx, p.y2 - cy);
        const [ax, ay, bx, by] = fromFirst
          ? [p.x1, p.y1, p.x2, p.y2]
          : [p.x2, p.y2, p.x1, p.y1];
        const faded =
          regionLook &&
          (regionLook(cacheRegion.id).opacity < 0.5 || regionLook(flashRegion.id).opacity < 0.5);
        return (
          // A rect, not a line: a level line has an empty bounding box.
          <rect
            className="save-stroke"
            data-save={saved.toFixed(3)}
            x={ax + MARGIN}
            y={ay + MARGIN - 0.55}
            width={Math.hypot(bx - ax, by - ay) * saved}
            height={1.1}
            transform={`rotate(${(Math.atan2(by - ay, bx - ax) * 180) / Math.PI} ${ax + MARGIN} ${ay + MARGIN})`}
            fill={SAVE_STROKE}
            opacity={faded ? 0.25 : 1}
            pointerEvents="none"
          />
        );
      })()}
      {state?.phase === "dark" && flashRegion && flashRegion.h >= 9 && (
        // The pack reads 0 J here and nothing is at risk: flash needs no power
        // to keep what was saved.
        <g className="flash-keeps" pointerEvents="none" style={lookStyle(flashRegion.id)}>
          <text
            x={rx(flashRegion) + flashRegion.w / 2}
            y={ry(flashRegion) + flashRegion.h / 2 + 1.2}
            textAnchor="middle"
            fill={INK}
            fontSize={1.4}
          >
            keeps the image
          </text>
          <text
            x={rx(flashRegion) + flashRegion.w / 2}
            y={ry(flashRegion) + flashRegion.h / 2 + 3.1}
            textAnchor="middle"
            fill={INK}
            fontSize={1.4}
          >
            without power
          </text>
        </g>
      )}
      {parity &&
        anatomy.regions
          .filter((r) => r.kind === "drive")
          .map((r) => (
            <text
              key={r.id}
              className="parity-note"
              x={rx(r) + r.w / 2}
              y={ry(r) + r.h - 1.8}
              textAnchor="middle"
              fill={INK}
              fontSize={1.5}
              pointerEvents="none"
              style={lookStyle(r.id)}
            >
              {parity}
            </text>
          ))}
      {gauge && state && energy && energyRegion && energyRegion.h >= 9 && (() => {
        // The pack as a joule gauge, 0 at the bottom to a new pack at the top.
        const e = energyRegion;
        const gx = rx(e) + 0.8;
        const gw = 2.2;
        const top = ry(e) + 0.9;
        const gh = e.h - 1.8;
        const y = (frac: number) => top + gh * (1 - frac);
        const lx = gx + gw + 1.2; // labels to the right of the gauge
        const style = KIND_STYLE[e.kind];
        const fillColor = gauge.armed ? style.text : style.stroke;
        const spentJ = gauge.spent * energy.packNewJoules;
        return (
          <g
            className="pack-gauge"
            data-fill={gauge.fill.toFixed(4)}
            data-arm={gauge.arm.toFixed(4)}
            data-armed={gauge.armed ? "yes" : "no"}
            pointerEvents="none"
            style={lookStyle(e.id)}
          >
            <defs>
              <pattern
                id={hatchId}
                width={0.7}
                height={0.7}
                patternUnits="userSpaceOnUse"
                patternTransform="rotate(45)"
              >
                <rect width={0.7} height={0.7} fill={FRAME_FILL} />
                <rect width={0.25} height={0.7} fill={style.text} />
              </pattern>
            </defs>
            <rect
              x={gx}
              y={top}
              width={gw}
              height={gh}
              fill={FRAME_FILL}
              stroke={INK_MUTED}
              strokeWidth={0.15}
            />
            <rect
              className="pack-gauge-fill"
              x={gx}
              y={y(gauge.fill)}
              width={gw}
              height={gh * gauge.fill}
              fill={fillColor}
            />
            {gauge.spent > 0 && (
              <rect
                className="pack-gauge-spent"
                x={gx}
                y={y(gauge.fill + gauge.spent)}
                width={gw}
                height={gh * gauge.spent}
                fill={`url(#${hatchId})`}
              />
            )}
            {/* An aged pack's ceiling: named to the left, outside the region. */}
            <line
              x1={rx(e) - 8.6}
              y1={y(gauge.aged)}
              x2={gx + gw + 0.3}
              y2={y(gauge.aged)}
              stroke={INK_SOFT}
              strokeWidth={0.15}
              strokeDasharray="0.5 0.4"
            />
            <text x={rx(e) - 0.6} y={y(gauge.aged) - 0.4} textAnchor="end" fill={INK_SOFT} fontSize={1.3}>
              aged {joules(energy.packAgedJoules)}
            </text>
            <text x={rx(e) - 0.6} y={y(gauge.aged) + 1.4} textAnchor="end" fill={INK_SOFT} fontSize={1.1}>
              illustrative
            </text>
            {/* The arming line, with its label standing on it. */}
            <line
              x1={gx - 0.3}
              y1={y(gauge.arm)}
              x2={lx + 8.4}
              y2={y(gauge.arm)}
              stroke={INK}
              strokeWidth={0.22}
            />
            <text x={lx} y={y(gauge.arm) - 0.35} fill={INK} fontSize={1.4}>
              arm {joules(energy.armThresholdJoules)}
            </text>
            {/* What one save costs, with its label hanging under it. */}
            <line
              x1={gx - 0.3}
              y1={y(gauge.saveLow)}
              x2={lx + 12.4}
              y2={y(gauge.saveLow)}
              stroke={INK_SOFT}
              strokeWidth={0.12}
            />
            <text x={lx} y={y(gauge.saveLow) + 1.35} fill={INK_SOFT} fontSize={1.4}>
              one save {joules(energy.saveJoules)}
            </text>
            <text className="pack-gauge-now" x={lx} y={ry(e) + e.h - 0.8} fill={INK} fontSize={1.3}>
              {gauge.spent > 0
                ? `${joules(state.packJoules)} · ${joules(spentJ)} spent`
                : `${joules(state.packJoules)} now`}
            </text>
          </g>
        );
      })()}
      {state && maxAcked !== undefined && maxAcked > 0 && (() => {
        // Where every acknowledged write is. The bar's length is the
        // acknowledged count, so a power cut can only move its colours.
        const segs = ledgerSegments(state, maxAcked, LEDGER_W);
        const x0 = LEDGER_X + MARGIN;
        const y0 = anatomy.height + MARGIN - 3.0;
        const end = x0 + segs[segs.length - 1].x1;
        const lost = segs[segs.length - 1];
        const stubW = Math.max(0.5, (state.unackedWritesDropped * LEDGER_W) / maxAcked);
        return (
          <g
            className="write-ledger"
            data-length={(end - x0).toFixed(3)}
            data-lost={state.acknowledgedWritesLost}
          >
            <title>
              {`Acknowledged writes ${count(state.writesAcknowledged)}: ${segs
                .map((g) => `${count(g.count)} ${LEDGER_LABEL[g.key]}`)
                .join(", ")}`}
            </title>
            <text x={x0 - 1.4} y={y0 + 1.25} textAnchor="end" fill={INK} fontSize={1.4}>
              acknowledged {count(state.writesAcknowledged)}
            </text>
            <rect
              x={x0}
              y={y0}
              width={LEDGER_W}
              height={LEDGER_H}
              fill="none"
              stroke="#2a3648"
              strokeWidth={0.15}
              strokeDasharray="0.6 0.5"
            />
            {segs
              .filter((g) => g.key !== "lost" && g.x1 > g.x0)
              .map((g) => (
                <rect
                  key={g.key}
                  className={`ledger-seg ledger-${g.key}`}
                  x={x0 + g.x0}
                  y={y0}
                  width={g.x1 - g.x0}
                  height={LEDGER_H}
                  fill={LEDGER_COLOR[g.key]}
                />
              ))}
            {/* Lost is drawn even at zero: a tick where the segment would be. */}
            <rect
              className="ledger-seg ledger-lost"
              x={x0 + lost.x0}
              y={y0 - 0.5}
              width={Math.max(0.3, lost.x1 - lost.x0)}
              height={LEDGER_H + 1.0}
              fill={LEDGER_COLOR.lost}
            />
            {state.unackedWritesDropped > 0 && (
              <>
                <rect
                  className="ledger-unacked"
                  x={end + 1.0}
                  y={y0 + 0.3}
                  width={stubW}
                  height={LEDGER_H - 0.6}
                  fill={INK_MUTED}
                />
                <text x={end + 1.0 + stubW + 0.7} y={y0 + 1.2} fill={INK_MUTED} fontSize={1.3}>
                  never acknowledged {count(state.unackedWritesDropped)}
                </text>
              </>
            )}
            {segs.map((g, i) => (
              <g key={g.key}>
                <rect
                  x={x0 + i * 15}
                  y={y0 + LEDGER_H + 1.35}
                  width={1.1}
                  height={1.1}
                  fill={LEDGER_COLOR[g.key]}
                />
                <text
                  className={`ledger-label ledger-label-${g.key}`}
                  x={x0 + i * 15 + 1.7}
                  y={y0 + LEDGER_H + 2.4}
                  fill={INK_SOFT}
                  fontSize={1.3}
                >
                  {LEDGER_LABEL[g.key]} {count(g.count)}
                </text>
              </g>
            ))}
          </g>
        );
      })()}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SERVER — where the writes come from
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        DRIVES — where every write must end up
      </text>
    </svg>
    </MapFrame>
  );
}
