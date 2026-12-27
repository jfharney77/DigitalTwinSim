import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  SUPPLY_RATING_W,
  cordWatts,
  cordWidth,
  ledgerText,
  movedWatts,
  socketGauge,
  supplyShare,
} from "../socketLedger";
import type { LedgerState } from "../socketLedger";

// Data-driven renderer for the tower and its surroundings: draws whatever
// regions the backend sends, so a different server is data (anatomy.py), not
// code. The `active` set lights regions up during playback. Three things are
// derived from region kinds, never hard-coded: the chassis outline (the box
// around everything that is not the room or the socket), a power cord from
// the wall socket to each supply (lit only while that supply has AC), and
// the air path from the room, through the fan wall, back to the room (drawn
// only while the fans turn).

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["room", "outlet", "storage", "raid", "cooling", "cpu", "memory", "power", "management", "network", "expansion", "boot"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that are the building, not the server.
const BUILDING_KINDS: RegionKind[] = ["room", "outlet"];
const CHASSIS_PAD = 1.1;
// The strip added at the right for the socket gauge, when a ledger is drawn.
const GAUGE_STRIP = 13;
const GAUGE_H = 30;

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  ledger,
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
  // DCI-251: the step's AC ledger. Cords take the width of their watts, each
  // supply gets a load bar and the socket a gauge. The nth supply is the nth
  // cord of the ledger. Without it the map draws as before.
  ledger?: { state: LedgerState; previous: LedgerState | null };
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
  const baseMap = useAccessibleMap({
    name: anatomy.name,
    regions: anatomy.regions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const ledgerSays = ledger ? ledgerText(ledger.state, ledger.previous) : "";
  const a11yMap = ledgerSays
    ? {
        ...baseMap,
        description: `${baseMap.description} ${ledgerSays}`,
        announcement: `${baseMap.announcement} ${ledgerSays}`.trim(),
      }
    : baseMap;
  const strip = ledger ? GAUGE_STRIP : 0;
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
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN + strip} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W + strip} ${H + 4}`;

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
        width={W - 1 + strip}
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
      {outlet && ledger && (
        <CordLedger outlet={outlet} supplies={supplies} ledger={ledger} />
      )}
      {outlet && !ledger && (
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
      {ledger &&
        supplies.map((p, i) => {
          const share = supplyShare(cordWatts(ledger.state)[i] ?? 0);
          const x = rx(p) + 1;
          const y = ry(p) + p.h - 1.3;
          return (
            <g key={p.id} className="supply-share" pointerEvents="none">
              <text
                x={rx(p) + p.w / 2}
                y={y - 0.5}
                textAnchor="middle"
                fontSize={1.25}
                fill={isLit(p.id) || p.id === selected ? "var(--accent)" : KIND_STYLE.power.text}
              >
                {(share * 100).toFixed(1)} %{i === 0 ? ` of ${SUPPLY_RATING_W} W rating` : ""}
              </text>
              <rect x={x} y={y} width={p.w - 2} height={0.7} rx={0.2} fill="#0d1420" />
              <rect x={x} y={y} width={(p.w - 2) * share} height={0.7} rx={0.2} fill="#d6c860" />
            </g>
          );
        })}
      {outlet && ledger && <SocketGauge x={W + 0.5} y={ry(outlet)} outlet={outlet} state={ledger.state} />}
      {/* Orientation: side view, panel off, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — room air in, drive bay, fan wall
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — supplies, ports, room air out, wall socket
      </text>
    </svg>
    </MapFrame>
  );
}

// Each cord as wide as its watts (square-root scale). A cord that has just
// gone dead keeps the dashed outline of the width it had.
function CordLedger({
  outlet,
  supplies,
  ledger,
}: {
  outlet: TowerRegion;
  supplies: TowerRegion[];
  ledger: { state: LedgerState; previous: LedgerState | null };
}) {
  const now = cordWatts(ledger.state);
  const moved = movedWatts(ledger.state, ledger.previous);
  const x1 = outlet.x + MARGIN;
  const y1 = outlet.y + outlet.h / 2 + MARGIN;
  return (
    <g className="power-cords cord-ledger" pointerEvents="none">
      {supplies.map((p, i) => {
        const watts = now[i] ?? 0;
        const x2 = p.x + p.w + MARGIN;
        const y2 = p.y + p.h / 2 + MARGIN;
        const lost = moved?.from === i;
        const half = lost ? cordWidth(moved.watts) / 2 : 0;
        // Clear of the cord: above one that runs level, below the supply end
        // of one that drops.
        const drops = y2 - y1 > 2;
        const mid = (x1 + x2) / 2;
        const labelY = drops ? y2 + 1.9 : Math.min(y1, y2) - 0.9;
        return (
          <g key={p.id} data-cord-watts={watts}>
            {watts > 0 ? (
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#d6c860" strokeWidth={cordWidth(watts)} />
            ) : lost ? (
              <polygon
                points={`${x1},${y1 - half} ${x2},${y2 - half} ${x2},${y2 + half} ${x1},${y1 + half}`}
                fill="none"
                stroke="#d6c860"
                strokeWidth={0.15}
                strokeDasharray="0.5 0.35"
              />
            ) : (
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#4a4630" strokeWidth={0.3} strokeDasharray="0.8 0.8" />
            )}
            <text x={mid} y={labelY} textAnchor="middle" fontSize={1.15} fill="#d6c860">
              {watts} W
            </text>
            {moved && !lost && (
              <text
                className="cord-moved"
                x={mid}
                y={labelY + (drops ? 1.5 : -1.5)}
                textAnchor="middle"
                fontSize={1.15}
                fill="#d6c860"
              >
                (+{moved.watts})
              </text>
            )}
          </g>
        );
      })}
    </g>
  );
}

// The socket's current on a bar from zero to the breaker.
function SocketGauge({
  x,
  y,
  outlet,
  state,
}: {
  x: number;
  y: number;
  outlet: TowerRegion;
  state: LedgerState;
}) {
  const g = socketGauge(state);
  const yAt = (amps: number) => y + GAUGE_H * (1 - Math.min(1, amps / g.breaker));
  const tx = x + 2.6;
  const label = { fontSize: 1.35, fill: "#b4c2d6" };
  return (
    <g className="socket-gauge" pointerEvents="none" data-amps={g.amps}>
      <line
        x1={outlet.x + outlet.w + MARGIN}
        y1={y + outlet.h / 2}
        x2={x}
        y2={y + outlet.h / 2}
        stroke="#8494aa"
        strokeWidth={0.2}
      />
      <rect x={x} y={y} width={2} height={GAUGE_H} fill="#101a2a" stroke="#8494aa" strokeWidth={0.2} />
      <rect x={x} y={yAt(g.amps)} width={2} height={GAUGE_H * g.fill} fill="#d6c860" />
      {[g.breaker, g.continuous].map((a) => (
        <line key={a} x1={x - 0.4} y1={yAt(a)} x2={x + 2.4} y2={yAt(a)} stroke="#b4c2d6" strokeWidth={0.3} />
      ))}
      <text x={tx} y={yAt(g.breaker) + 1} {...label}>{g.breaker} A</text>
      <text x={tx} y={yAt(g.breaker) + 2.6} {...label}>breaker</text>
      <text x={tx} y={yAt(g.continuous) + 0.5} {...label}>{g.continuous} A</text>
      <text x={tx} y={yAt(g.continuous) + 2.1} {...label}>continuous</text>
      <text x={tx} y={y + GAUGE_H - 2} fontSize={1.6} fill="#d6c860">{g.amps.toFixed(2)} A</text>
      <text x={tx} y={y + GAUGE_H - 0.3} {...label}>drawn now</text>
      <text x={x} y={y + GAUGE_H + 2.4} {...label}>{g.headroom.toFixed(2)} A</text>
      <text x={x} y={y + GAUGE_H + 4} {...label}>to spare</text>
    </g>
  );
}
