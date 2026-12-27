import type React from "react";
import type { IndexAnatomy, IndexRegion, PathLink, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  ageText,
  blindSummary,
  buildBars,
  dialArc,
  dialPoint,
  dialTurn,
  showsFirstBuild,
  wedges,
  youngestAge,
} from "../blindWedges";
import type { WedgeCluster, WedgeStep } from "../blindWedges";

// DCI-370: what the index cannot see. The trace page passes this; the tour,
// the compare view and the anatomy page do not, and draw as before.
export interface BlindSpot {
  clusters: WedgeCluster[];
  trace: WedgeStep[];
  step: WedgeStep;
}

// The full wedge's base and height, and the first-build bar's length, in the
// anatomy's own units. A cluster's namespace block is 17 x 13.
const WEDGE_W = 6;
const WEDGE_H = 6;
const BAR_W = 10;

// Data-driven metadata-path renderer: draws whatever regions and links the
// backend sends, so another cluster is data (anatomy.py), not code. The
// path is drawn from anatomy.links: "export" hops carry metadata from each
// cluster to the index, "ask" hops carry a question from the client to the
// index. A hop is drawn heavy only while both of its ends are lit, so on
// the query step the left half of the map is visibly dark.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["namespace", "snapshot", "changelist", "transfer", "boundary", "index", "dashboard", "client", "ghost"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_LIT: Record<PathLink["kind"], string> = {
  export: "#6ab585",
  ask: "#c9a94f",
};

export function IndexPathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
  blind,
}: {
  anatomy: IndexAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Drawn over the regions, in the map's own coordinates (the compare view's
  // outlines), and the two captions under the map when it is the other design.
  overlay?: React.ReactNode;
  captions?: string[];
  blind?: BlindSpot;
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
  const rx = (r: IndexRegion) => r.x + MARGIN;
  const ry = (r: IndexRegion) => r.y + MARGIN;
  const cy = (r: IndexRegion) => ry(r) + r.h / 2;
  const cx = (r: IndexRegion) => rx(r) + r.w / 2;

  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const lit = (id: string) => active?.has(id) ?? false;
  const clamp = (v: number, lo: number, hi: number) =>
    Math.min(Math.max(v, lo), hi);

  // Where a hop leaves one block and enters the next: straight across when
  // the blocks sit side by side, straight up or down when they are stacked.
  const ends = (a: IndexRegion, b: IndexRegion) => {
    if (b.x >= a.x + a.w) {
      const y = clamp(cy(a), ry(b) + 1, ry(b) + b.h - 1);
      return { x1: rx(a) + a.w, y1: cy(a), x2: rx(b), y2: y };
    }
    if (b.x + b.w <= a.x) {
      const y = clamp(cy(a), ry(b) + 1, ry(b) + b.h - 1);
      return { x1: rx(a), y1: cy(a), x2: rx(b) + b.w, y2: y };
    }
    const down = b.y >= a.y + a.h;
    return {
      x1: cx(a),
      y1: down ? ry(a) + a.h : ry(a),
      x2: cx(b),
      y2: down ? ry(b) : ry(b) + b.h,
    };
  };

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: IndexRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
    const isStrip = r.kind === "boundary";
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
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
          // The boundary strip sits over the export paths, translucent, so the
          // paths show through it and its label stays readable.
          fillOpacity={isStrip ? 0.8 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The walk that is never made is always drawn dashed.
          strokeDasharray={isGhost ? "1.2 0.9" : undefined}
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
            y={ry(r) + (r.h < 8 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
  };

  // Labels drawn on a block take that block's own label colour, so they pass
  // on its fill lit or dark.
  const inkOn = (r: IndexRegion) =>
    r.id === selected || lit(r.id) ? "var(--accent)" : KIND_STYLE[r.kind].text;
  const count = (x: number) => x.toLocaleString("en-US");

  const renderBlind = (b: BlindSpot) => {
    const age = b.step.indexAgeMinutes;
    const index = byId.get("index");
    const floor = youngestAge(b.trace);
    return (
      <g
        className="blind-layer"
        role="img"
        aria-label={blindSummary(b.clusters, b.trace, b.step).join(" ")}
        pointerEvents="none"
      >
        {age !== null &&
          wedges(b.clusters, b.trace, age).map((w) => {
            const r = byId.get(w.regionId);
            if (!r) return null;
            const ink = inkOn(r);
            const x0 = rx(r) + 1;
            const yb = ry(r) + r.h - 0.8;
            const tri = (side: number) =>
              `${x0},${yb} ${x0 + WEDGE_W * side},${yb} ${x0 + WEDGE_W * side},${yb - WEDGE_H * side}`;
            return (
              <g key={w.clusterId} className="blind-wedge" data-cluster={w.clusterId} data-largest={w.largest || undefined}>
                <polygon points={tri(1)} fill="none" stroke={ink} strokeWidth={0.12} strokeDasharray="0.5 0.4" opacity={0.6} />
                <polygon
                  points={tri(w.side)}
                  fill={ink}
                  fillOpacity={w.largest ? 0.9 : 0.55}
                  stroke={ink}
                  strokeWidth={0.12}
                />
                <text x={x0} y={ry(r) + 5.3} fill={ink} fontSize={1.4}>
                  {count(w.unseenK)} k unseen
                </text>
                {w.largest && (
                  <text x={rx(r) + r.w - 0.8} y={yb - 0.3} textAnchor="end" fill={ink} fontSize={1.3}>
                    most unseen
                  </text>
                )}
              </g>
            );
          })}

        {showsFirstBuild(b.step.phase) &&
          buildBars(b.clusters).map((bar) => {
            const r = byId.get(`changelist-${bar.clusterId}`);
            if (!r) return null;
            const ink = inkOn(r);
            const x0 = rx(r) + (r.w - BAR_W) / 2;
            const y0 = ry(r) + 8.4;
            return (
              <g key={bar.clusterId} className="blind-build" data-cluster={bar.clusterId} data-slowest={bar.slowest || undefined}>
                <text x={x0} y={ry(r) + 5.4} fill={ink} fontSize={1.3}>
                  first build
                </text>
                <text x={x0} y={ry(r) + 7.5} fill={ink} fontSize={1.4}>
                  {count(bar.minutes)} min
                </text>
                <rect x={x0} y={y0} width={BAR_W} height={1.3} fill="none" stroke={ink} strokeWidth={0.12} opacity={0.6} />
                <rect x={x0} y={y0} width={BAR_W * bar.share} height={1.3} fill={ink} fillOpacity={bar.slowest ? 0.9 : 0.55} />
                {bar.slowest && (
                  <text x={x0} y={ry(r) + 11.9} fill={ink} fontSize={1.3}>
                    sets the wait
                  </text>
                )}
              </g>
            );
          })}

        {index &&
          (() => {
            const ink = inkOn(index);
            const dx = cx(index);
            const dy = ry(index) + 12;
            const R = 4;
            const turn = dialTurn(age);
            const tick = floor === null ? null : dialTurn(floor);
            const [hx, hy] = dialPoint(dx, dy, R, turn);
            return (
              <g className="blind-clock" data-age={age ?? undefined}>
                <circle cx={dx} cy={dy} r={R} fill="none" stroke={ink} strokeWidth={0.2} opacity={0.45} />
                {age !== null && (
                  <>
                    <path d={dialArc(dx, dy, R, turn)} fill="none" stroke={ink} strokeWidth={0.9} />
                    <line x1={dx} y1={dy} x2={hx} y2={hy} stroke={ink} strokeWidth={0.25} />
                  </>
                )}
                {tick !== null &&
                  (() => {
                    const [ax, ay] = dialPoint(dx, dy, R + 0.7, tick);
                    const [bx, by] = dialPoint(dx, dy, R + 1.8, tick);
                    return <line className="blind-clock-floor" x1={ax} y1={ay} x2={bx} y2={by} stroke={ink} strokeWidth={0.3} />;
                  })()}
                <text x={dx} y={dy + R + 3.6} textAnchor="middle" fill={ink} fontSize={1.6}>
                  {ageText(age)}
                </text>
                {age !== null && floor !== null && (
                  <text x={dx} y={dy + R + 5.9} textAnchor="middle" fill={ink} fontSize={1.3}>
                    never under {count(floor)} min
                  </text>
                )}
              </g>
            );
          })()}
      </g>
    );
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: metadata-path map`}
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

      {/* The path, from the backend's link list. Export hops are solid;
          ask hops are dashed, since a question is not a transfer. */}
      <g fill="none">
        {anatomy.links.map((link) => {
          const a = byId.get(link.a);
          const b = byId.get(link.b);
          if (!a || !b) return null;
          const busy = lit(a.id) && lit(b.id);
          const e = ends(a, b);
          return (
            <line
              key={`${link.kind}-${link.a}-${link.b}`}
              className={busy ? "path-link path-link-busy" : "path-link"}
              data-kind={link.kind}
              {...e}
              stroke={busy ? LINK_LIT[link.kind] : "#232e42"}
              strokeWidth={busy ? 0.5 : 0.2}
              strokeDasharray={link.kind === "ask" ? "0.9 0.7" : undefined}
              opacity={busy ? 0.95 : 0.8}
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      {overlay}

      {blind && renderBlind(blind)}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "← ON THE CLUSTERS"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "OFF THE CLUSTERS →"}
      </text>
    </svg>
    </MapFrame>
  );
}
