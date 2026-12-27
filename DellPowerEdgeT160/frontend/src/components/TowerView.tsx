import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";
import { badgeAt, downtimeCells, rings } from "../exposedGlyphs";
import { CELL_FILL, EXPOSED_RED } from "./DowntimeBand";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven renderer for the tower and its surroundings: draws whatever
// regions the backend sends, so a different server is data (anatomy.py), not
// code. The `active` set lights regions up during playback. Three things are
// derived from region kinds, never hard-coded: the chassis outline (the box
// around everything that is not the room or the socket), a power cord from
// the wall socket to the supply (lit only while the supply has AC), and
// the air path from the room, through the chassis, back to the room (drawn
// only while a fan turns).

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["room", "outlet", "storage", "raid", "cooling", "cpu", "memory", "power", "management", "network", "expansion", "boot"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that are the building, not the server.
const BUILDING_KINDS: RegionKind[] = ["room", "outlet"];
const CHASSIS_PAD = 1.1;

// The strip under the map: the two orientation labels, and below them the
// downtime band when the page passes one.
const STRIP = 4;
const BAND_STRIP = 10;
const BAND_H = 2.2;

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  exposed,
  failed,
  downtime,
}: {
  anatomy: TowerAnatomy;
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
  // Drawn over the cords and under the blocks (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // DCI-231. The regions whose single failure stops the server, ringed in
  // red, and the ones that fail on this step, whose ring is solid.
  exposed?: string[];
  failed?: string[];
  // The hours the server has been down so far, and the year's total.
  downtime?: { planned: number; unplanned: number; total: number; label: string };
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
  const rx = (r: TowerRegion) => r.x + MARGIN;
  const ry = (r: TowerRegion) => r.y + MARGIN;
  // The chassis: one box around everything that is not the building.
  const parts = anatomy.regions.filter((r) => !BUILDING_KINDS.includes(r.kind));
  const box =
    parts.length > 0
      ? {
          x0: Math.min(...parts.map((r) => r.x)),
          y0: Math.min(...parts.map((r) => r.y)),
          x1: Math.max(...parts.map((r) => r.x + r.w)),
          y1: Math.max(...parts.map((r) => r.y + r.h)),
        }
      : null;
  const isLit = (id: string) => active?.has(id) ?? false;
  const outlet = anatomy.regions.find((r) => r.kind === "outlet") ?? null;
  const supplies = anatomy.regions.filter((r) => r.kind === "power");
  const rooms = anatomy.regions.filter((r) => r.kind === "room");
  const fans = anatomy.regions.filter((r) => r.kind === "cooling");
  const airMoving = fans.some((f) => isLit(f.id));
  const chassisLook = parts[0] ? regionLook?.(parts[0].id) : undefined;
  // Air lanes: a few horizontal streams from the front room region, through
  // the chassis, to the rear one.
  const intake = rooms.length > 0 ? rooms.reduce((a, b) => (a.x <= b.x ? a : b)) : null;
  const exhaust = rooms.length > 1 ? rooms.reduce((a, b) => (a.x >= b.x ? a : b)) : null;
  const lanes =
    box && intake && exhaust
      ? [0.3, 0.55, 0.8].map((f) => box.y0 + (box.y1 - box.y0) * f)
      : [];
  const strip = downtime ? BAND_STRIP : STRIP;
  const ringList = rings(anatomy.regions, exposed ?? [], failed ?? []);
  const badge = box && ringList.length > 0 ? badgeAt(box, CHASSIS_PAD) : null;
  const bandW = W - 2 * MARGIN;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + strip) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + strip}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} side view`}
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
      {/* The chassis, outlined under its parts. Outside it: the building. */}
      <g
        className="chassis-outline"
        pointerEvents="none"
        style={chassisLook ? { opacity: Math.max(chassisLook.opacity, 0.35) } : undefined}
      >
        {box && (
          <rect
            x={box.x0 + MARGIN - CHASSIS_PAD}
            y={box.y0 + MARGIN - CHASSIS_PAD}
            width={box.x1 - box.x0 + 2 * CHASSIS_PAD}
            height={box.y1 - box.y0 + 2 * CHASSIS_PAD}
            rx={1}
            fill="#101a2a"
            stroke="#3a4a6b"
            strokeOpacity={0.8}
            strokeWidth={0.22}
          />
        )}
      </g>
      {/* The air path: from the room, through the chassis, back to the room. */}
      {airMoving && box && intake && exhaust && (
        <g className="air-path" pointerEvents="none">
          {lanes.map((y) => (
            <line
              key={y}
              x1={intake.x + intake.w + MARGIN}
              y1={y + MARGIN}
              x2={exhaust.x + MARGIN}
              y2={y + MARGIN}
              stroke="#4fa08a"
              strokeOpacity={0.35}
              strokeWidth={0.3}
              strokeDasharray="1.4 1"
            />
          ))}
        </g>
      )}
      {/* One cord from the wall socket to each supply; lit while it has AC. */}
      {outlet && (
        <g className="power-cords" pointerEvents="none">
          {supplies.map((p) => {
            const live = isLit(p.id) && isLit(outlet.id);
            return (
              <line
                key={p.id}
                x1={outlet.x + MARGIN}
                y1={outlet.y + outlet.h / 2 + MARGIN}
                x2={p.x + p.w + MARGIN}
                y2={p.y + p.h / 2 + MARGIN}
                stroke={live ? "#d6c860" : "#4a4630"}
                strokeWidth={live ? 0.55 : 0.3}
                strokeDasharray={live ? undefined : "0.8 0.8"}
              />
            );
          })}
        </g>
      )}
      {overlay}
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
      {/* A red ring on every part with no spare, and how many there are. */}
      {ringList.length > 0 && (
        <g className="exposed-rings" pointerEvents="none">
          {ringList.map((ring) => {
            const look = regionLook?.(ring.id);
            return (
              <rect
                key={ring.id}
                data-ring={ring.id}
                data-ring-failed={ring.failed}
                x={ring.cx - ring.halfW + MARGIN}
                y={ring.cy - ring.halfH + MARGIN}
                width={2 * ring.halfW}
                height={2 * ring.halfH}
                rx={1.4}
                fill="none"
                stroke={EXPOSED_RED}
                strokeWidth={ring.failed ? 0.8 : 0.45}
                strokeDasharray={ring.failed ? undefined : "1.6 0.9"}
                style={
                  look
                    ? {
                        // The part that just failed keeps its ring at full strength.
                        opacity: ring.failed ? 1 : look.opacity,
                        transform: `translate(${look.dx}px, ${look.dy}px)`,
                      }
                    : undefined
                }
              />
            );
          })}
          {badge && (
            <g className="exposed-badge">
              <circle cx={badge.x + MARGIN} cy={badge.y + MARGIN} r={1.9} fill={EXPOSED_RED} />
              <text
                x={badge.x + MARGIN}
                y={badge.y + MARGIN + 0.85}
                textAnchor="middle"
                fill="#0d1420"
                fontSize={2.4}
                fontWeight={700}
              >
                {ringList.length}
              </text>
            </g>
          )}
        </g>
      )}
      {/* The hours down so far, one cell an hour, against the year's total. */}
      {downtime && (
        <g className="downtime-band" pointerEvents="none">
          {downtimeCells(downtime.planned, downtime.unplanned, downtime.total, bandW).map((c) => (
            <rect
              key={c.x}
              data-cell={c.kind}
              x={c.x + MARGIN}
              y={H + 4.2}
              width={c.w}
              height={BAND_H}
              {...CELL_FILL[c.kind]}
            />
          ))}
          <text x={MARGIN} y={H + 8.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
            {downtime.label}
          </text>
        </g>
      )}
      {/* Orientation: side view, cover off, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT: room air in, drive bays
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR: one supply, fan, ports, wall socket
      </text>
    </svg>
    </MapFrame>
  );
}
