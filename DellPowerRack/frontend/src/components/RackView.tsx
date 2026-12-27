import type { Connection, RackAnatomy, RackId, RackRegion, RegionKind } from "../types";
import { RACKS, inRackOnSiteText, ledgerText, rackLedger, threadPath } from "../threadLayout";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven site renderer: draws whatever regions the backend sends, so a
// different set of racks is data (anatomy.py), not code. Two things are
// derived here rather than drawn by hand. Each rack's outline comes from the
// regions that name it in `rack`, so "the rack is the unit" is visible. And
// the short lines at the rack edges come from the anatomy's `site`
// connections, the only ones made at the customer's site; with a `made` set
// they are drawn heavy once the trace has made them.
//
// DCI-151 adds the work the factory did. Every `internal` connection is a
// thin thread routed by threadLayout.ts: faint and broken until the trace has
// made it, solid after. Each rack's outline carries a tag that reads "Tested
// at factory" once the trace has validated the racks, and a line under each
// rack counts what was made at the factory and what was made on site. A
// fourth line is the twin's zero: in-rack work done on site.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["dock", "power", "management", "compute", "switch", "storage", "cabling", "cdu", "air", "sitepower", "sitenetwork", "facility"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// A thread takes the colour of the region family that carries its medium.
const MEDIUM_STROKE: Record<Connection["medium"], string> = {
  power: KIND_STYLE.power.stroke,
  data: KIND_STYLE.cabling.stroke,
  management: KIND_STYLE.management.stroke,
  coolant: KIND_STYLE.cdu.stroke,
};

const NOTE_TEXT = "#8494aa"; // the map's own caption colour
const SEAL_TEXT = "#d7e0ea";
const BROKEN_ZERO = "#ff8a80"; // the zero chip, if the zero is broken
const FAULT = "#ff5a4f"; // a link that is down, and the rack held for it
const REMADE = "#ffc857"; // a connection made a second time, on site
const SEAL_W = 11.2;
const SEAL_H = 1.5;

const RACK_TITLE: Record<RackId, string> = {
  compute: "COMPUTE",
  network: "NETWORKING",
  storage: "STORAGE",
};

export function RackView({
  anatomy,
  active,
  made,
  madeOnSite,
  validated,
  failed,
  held,
  remade,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: RackAnatomy;
  active?: Set<string>;
  // Ids of connections the trace has made so far. Without it (the anatomy
  // and catalog pages) the site landings are drawn as plain guides.
  made?: Set<string>;
  // Ids that became made on a step located on site (threadLayout's
  // madeOnSiteIds). An internal id in here is in-rack work done on site.
  madeOnSite?: Set<string>;
  // The trace's racksValidated. Without it no seal is drawn.
  validated?: number;
  // The failure scenario: connections down now, racks held back from
  // production, and connections unmade and made again on site.
  failed?: Set<string>;
  held?: Set<RackId>;
  remade?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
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
  const rx = (r: RackRegion) => r.x + MARGIN;
  const ry = (r: RackRegion) => r.y + MARGIN;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const ledger = made ? rackLedger(anatomy.connections, anatomy.regions, made, madeOnSite, remade) : null;
  const inRackOnSite = ledger ? ledger.reduce((n, r) => n + r.inRackOnSite, 0) : 0;
  const rackCount = RACKS.filter((rack) => anatomy.regions.some((r) => r.rack === rack)).length;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: three racks and the site services around them`}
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
      {(["compute", "network", "storage"] as RackId[]).map((rack) => {
        const rs = anatomy.regions.filter((r) => r.rack === rack);
        if (rs.length === 0) return null;
        const x0 = Math.min(...rs.map((r) => r.x));
        const y0 = Math.min(...rs.map((r) => r.y));
        const x1 = Math.max(...rs.map((r) => r.x + r.w));
        const y1 = Math.max(...rs.map((r) => r.y + r.h));
        return (
          <g key={rack} pointerEvents="none">
            <rect
              x={x0 + MARGIN - 0.7}
              y={y0 + MARGIN - 0.7}
              width={x1 - x0 + 1.4}
              height={y1 - y0 + 1.4}
              rx={1}
              fill="none"
              stroke="#5a6b82"
              strokeWidth={0.35}
            />
            <text
              x={x0 + MARGIN}
              y={y1 + MARGIN + 2.3}
              textAnchor="start"
              fill="#8494aa"
              fontSize={1.5}
              letterSpacing={0.3}
            >
              {RACK_TITLE[rack]}
            </text>
          </g>
        );
      })}
      {anatomy.connections
        .filter((c) => c.scope === "site")
        .map((c) => {
          const svc = anatomy.regions.find((r) => r.id === c.source);
          const dock = anatomy.regions.find((r) => r.id === c.target);
          if (!svc || !dock) return null;
          const x = dock.x + dock.w / 2 + MARGIN;
          const fromAbove = svc.y < dock.y;
          const yDock = (fromAbove ? dock.y : dock.y + dock.h) + MARGIN;
          const ySvc = (fromAbove ? svc.y + svc.h : svc.y) + MARGIN;
          const isMade = made?.has(c.id) ?? false;
          return (
            <line
              key={c.id}
              className={isMade ? "site-landing site-landing-made" : "site-landing"}
              x1={x}
              y1={ySvc}
              x2={x}
              y2={yDock}
              stroke={isMade ? "var(--accent)" : "#46556a"}
              strokeWidth={isMade ? 0.7 : 0.3}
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
      {/* Factory threads: one per connection made inside a rack. Drawn over
          the regions because they run in the cabling column; they take no
          pointer events, so a region under one still selects. */}
      <g className="factory-threads" pointerEvents="none" fill="none">
        {anatomy.connections
          .filter((c) => c.scope === "internal")
          .map((c) => {
            const path = threadPath(c, anatomy.regions);
            if (!path) return null;
            const isMade = made?.has(c.id) ?? false;
            const isFailed = failed?.has(c.id) ?? false;
            const isRemade = remade?.has(c.id) ?? false;
            // In a tour, a thread fades with the dimmer of its two ends.
            const look = regionLook
              ? Math.min(regionLook(c.source).opacity, regionLook(c.target).opacity)
              : 1;
            return (
              <polyline
                key={c.id}
                className={
                  isFailed
                    ? "factory-thread factory-thread-failed"
                    : isRemade
                      ? "factory-thread factory-thread-made factory-thread-remade"
                      : isMade
                        ? "factory-thread factory-thread-made"
                        : "factory-thread"
                }
                data-medium={c.medium}
                points={path.points.map((p) => `${p.x + MARGIN},${p.y + MARGIN}`).join(" ")}
                stroke={isFailed ? FAULT : isRemade ? REMADE : MEDIUM_STROKE[c.medium]}
                strokeWidth={isFailed || isRemade ? 0.55 : isMade ? 0.2 : 0.12}
                strokeLinejoin="round"
                strokeDasharray={
                  isFailed
                    ? "1 0.6"
                    : isMade
                      ? c.medium === "management" ? "0.7 0.3" : undefined
                      : "0.25 0.55"
                }
                opacity={(isFailed || isRemade ? 1 : isMade ? 0.9 : 0.55) * look}
              />
            );
          })}
      </g>
      {/* The failure scenario: both ends of a link that is down, and the
          outline of a rack held back from production. */}
      {anatomy.connections
        .filter((c) => failed?.has(c.id))
        .flatMap((c) => [c.source, c.target])
        .map((id) => {
          const r = anatomy.regions.find((x) => x.id === id);
          return r ? (
            <rect
              key={id}
              className="failed-region"
              data-region={id}
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.8}
              fill="none"
              stroke={FAULT}
              strokeWidth={0.6}
              strokeDasharray="1.2 0.6" // the legend's "failed" mark
              pointerEvents="none"
            />
          ) : null;
        })}
      {[...(held ?? [])].map((rack) => {
        const rs = anatomy.regions.filter((r) => r.rack === rack);
        if (rs.length === 0) return null;
        const x0 = Math.min(...rs.map((r) => r.x)) + MARGIN;
        const x1 = Math.max(...rs.map((r) => r.x + r.w)) + MARGIN;
        const y0 = Math.min(...rs.map((r) => r.y)) + MARGIN;
        const y1 = Math.max(...rs.map((r) => r.y + r.h)) + MARGIN;
        return (
          <g key={rack} pointerEvents="none">
            <rect
              className="held-rack"
              x={x0 - 0.7}
              y={y0 - 0.7}
              width={x1 - x0 + 1.4}
              height={y1 - y0 + 1.4}
              rx={1}
              fill="none"
              stroke={FAULT}
              strokeWidth={0.45}
              strokeDasharray="1.4 0.8"
            />
            <text
              x={x1}
              y={y1 + 2.3}
              textAnchor="end"
              fill={BROKEN_ZERO}
              fontSize={1.5}
              letterSpacing={0.3}
            >
              HELD
            </text>
          </g>
        );
      })}
      {/* Seals: a tag on each rack's top edge, empty until the burn-in. */}
      {validated !== undefined &&
        RACKS.map((rack) => {
          const rs = anatomy.regions.filter((r) => r.rack === rack);
          if (rs.length === 0) return null;
          const xRight = Math.max(...rs.map((r) => r.x + r.w)) + MARGIN + 0.7;
          const yTop = Math.min(...rs.map((r) => r.y)) + MARGIN - 0.7;
          const tested = validated >= rackCount;
          return (
            <g key={rack} pointerEvents="none">
              <rect
                className={tested ? "factory-seal factory-seal-tested" : "factory-seal"}
                x={xRight - SEAL_W}
                y={yTop - SEAL_H + 0.6}
                width={SEAL_W}
                height={SEAL_H}
                rx={0.4}
                fill="#0d1420"
                stroke={tested ? "var(--accent)" : "#5a6b82"}
                strokeWidth={tested ? 0.3 : 0.2}
                strokeDasharray={tested ? undefined : "0.6 0.4"}
              />
              {tested && (
                <text
                  className="factory-seal-text"
                  x={xRight - SEAL_W / 2}
                  y={yTop - SEAL_H + 0.6 + 1.1}
                  textAnchor="middle"
                  fill={SEAL_TEXT}
                  fontSize={1.05}
                  letterSpacing={0.05}
                >
                  Tested at factory
                </text>
              )}
            </g>
          );
        })}
      {/* Ledger chips: counted from the connections and `made`, per rack. */}
      {ledger &&
        ledger.map((row) => {
          const rs = anatomy.regions.filter((r) => r.rack === row.rack);
          if (rs.length === 0) return null;
          return (
            <text
              key={row.rack}
              className="rack-ledger"
              data-rack={row.rack}
              x={Math.min(...rs.map((r) => r.x)) + MARGIN}
              y={H - 1.35}
              fill={NOTE_TEXT}
              fontSize={1.15}
              letterSpacing={0.05}
              pointerEvents="none"
            >
              {ledgerText(row)}
            </text>
          );
        })}
      {ledger && (
        <text
          className="rack-ledger-zero"
          x={W - MARGIN}
          y={H - 1.35}
          textAnchor="end"
          fill={inRackOnSite === 0 ? NOTE_TEXT : BROKEN_ZERO}
          fontSize={1.15}
          letterSpacing={0.05}
          pointerEvents="none"
        >
          {inRackOnSiteText(ledger)}
        </text>
      )}
      {/* Orientation: the site's services are outside the racks. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        OUTLINES — factory-built and tested
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        EDGE LINES — the site's only connections
      </text>
    </svg>
    </MapFrame>
  );
}
