import type { Connection, RegionKind, TrayAnatomy, TrayRegion } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven tray renderer: draws whatever regions the backend sends, so a
// different module list is data (anatomy.py), not code. Three things are
// derived here rather than drawn by hand. The tray's outline comes from the
// regions flagged `inTray`. The small marks where a module meets the manifold
// and midplane assembly come from the anatomy's `internal` connections: they
// are the blind mates, the only joins inside the tray. A module has two, one
// for signals and one for liquid, drawn side by side on the shared edge. And the lines that leave
// the outline come from its `edge` connections: rack mates at the rear,
// network cables at the front. With a `mated` set, each is drawn heavy once
// the trace has made it.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const CABLE = "#c9a94f"; // faceplate cables: real cables, drawn in their own colour

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["midplane", "compute", "network", "dpu", "power", "liquid", "rackpower", "rackspine", "rackcoolant", "fabric"];
export const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
export const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// Where a module's connector meets the assembly: a small mark on the edge the
// two rectangles share. `slot` of `slots` spreads a module's several mates
// along that edge so the signal mate and the liquid mate do not overlap.
function mateMark(s: TrayRegion, t: TrayRegion, slot = 0, slots = 1) {
  const eps = 1e-6;
  const along = (slot + 0.5) / slots; // 0..1 along the shared edge
  if (Math.abs(s.x + s.w - t.x) < eps || Math.abs(t.x + t.w - s.x) < eps) {
    const x = Math.abs(s.x + s.w - t.x) < eps ? t.x : t.x + t.w;
    const h = Math.min((s.h / slots) * 0.5, 3);
    return { x: x - 0.6, y: s.y + s.h * along - h / 2, w: 1.2, h };
  }
  const y = Math.abs(s.y + s.h - t.y) < eps ? t.y : t.y + t.h;
  const w = Math.min((s.w / slots) * 0.5, 3);
  return { x: s.x + s.w * along - w / 2, y: y - 0.6, w, h: 1.2 };
}

// An edge join: a straight run from the tray-side region to the outside one.
// `slot` of `slots` spreads several joins between the same two regions (the
// four network cables on one bay) so each is drawn as its own line.
function edgeLine(s: TrayRegion, t: TrayRegion, slot = 0, slots = 1) {
  const toRear = t.x > s.x;
  const lo = Math.max(s.y, t.y);
  const hi = Math.min(s.y + s.h, t.y + t.h);
  const y = hi > lo ? lo + ((hi - lo) * (slot + 0.5)) / slots : s.y + s.h / 2;
  return {
    x1: toRear ? s.x + s.w : s.x,
    x2: toRear ? t.x : t.x + t.w,
    y1: hi > lo ? y : s.y + s.h / 2,
    y2: hi > lo ? y : t.y + t.h / 2,
  };
}

export function TrayView({
  anatomy,
  active,
  mated,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: TrayAnatomy;
  active?: Set<string>;
  // Ids of connections mated right now. Without it (the anatomy and catalog
  // pages) every join is drawn as a plain guide.
  mated?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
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
  const rx = (r: TrayRegion) => r.x + MARGIN;
  const ry = (r: TrayRegion) => r.y + MARGIN;
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const tray = anatomy.regions.filter((r) => r.inTray);
  const tx0 = Math.min(...tray.map((r) => r.x));
  const ty0 = Math.min(...tray.map((r) => r.y));
  const tx1 = Math.max(...tray.map((r) => r.x + r.w));
  const ty1 = Math.max(...tray.map((r) => r.y + r.h));
  const ends = (c: Connection) => {
    const s = byId.get(c.source);
    const t = byId.get(c.target);
    return s && t ? { s, t } : null;
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: one compute tray, its midplane and the rack services at its edge`}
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
      {tray.length > 0 && (
        <g pointerEvents="none">
          <rect
            x={tx0 + MARGIN - 1.6}
            y={ty0 + MARGIN - 1.6}
            width={tx1 - tx0 + 3.2}
            height={ty1 - ty0 + 3.2}
            rx={1}
            fill="none"
            stroke="#5a6b82"
            strokeWidth={0.35}
          />
          <text
            x={tx0 + MARGIN - 1.4}
            y={ty0 + MARGIN - 2.6}
            textAnchor="start"
            fill="#8494aa"
            fontSize={1.5}
            letterSpacing={0.3}
          >
            COMPUTE TRAY
          </text>
        </g>
      )}
      {anatomy.connections
        .filter((c) => c.scope === "edge")
        .map((c, _i, edge) => {
          const e = ends(c);
          if (!e) return null;
          const mine = edge.filter((o) => o.source === c.source && o.target === c.target);
          const l = edgeLine(e.s, e.t, mine.indexOf(c), mine.length);
          const isMade = mated?.has(c.id) ?? false;
          const isCable = c.join === "cable";
          // A join is only as visible as the fainter of the two regions it ties.
          const joinOpacity = Math.min(
            regionLook?.(e.s.id).opacity ?? 1,
            regionLook?.(e.t.id).opacity ?? 1,
          );
          return (
            <line
              key={c.id}
              className={isMade ? "edge-join edge-join-made" : "edge-join"}
              opacity={joinOpacity}
              x1={l.x1 + MARGIN}
              y1={l.y1 + MARGIN}
              x2={l.x2 + MARGIN}
              y2={l.y2 + MARGIN}
              stroke={isMade ? (isCable ? CABLE : "var(--accent)") : "#46556a"}
              strokeWidth={isMade ? 0.6 : 0.3}
              strokeDasharray={isMade ? undefined : "0.8 0.6"}
              pointerEvents="none"
            />
          );
        })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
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
      {anatomy.connections
        .filter((c) => c.scope === "internal")
        .map((c, _i, internal) => {
          const e = ends(c);
          if (!e) return null;
          // This module's mates to the same target, in ledger order.
          const mine = internal.filter((o) => o.source === c.source && o.target === c.target);
          const m = mateMark(e.s, e.t, mine.indexOf(c), mine.length);
          const isMade = mated?.has(c.id) ?? false;
          // A liquid mate keeps the coolant colour once made, so the two
          // kinds of join can be told apart without a legend.
          const madeColour = c.carrier === "fluid" ? "#4fb3c9" : "var(--accent)";
          return (
            <rect
              key={c.id}
              className={isMade ? "blind-mate blind-mate-made" : "blind-mate"}
              x={m.x + MARGIN}
              y={m.y + MARGIN}
              width={m.w}
              height={m.h}
              rx={0.3}
              fill={isMade ? madeColour : "#0d1420"}
              stroke={isMade ? madeColour : "#5a6b82"}
              strokeWidth={0.2}
              pointerEvents="none"
            />
          );
        })}
      {/* Orientation: front at the left, the rack at the right. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — network cables plug into the faceplate
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — busbar, NVLink spine, coolant
      </text>
    </svg>
    </MapFrame>
  );
}
