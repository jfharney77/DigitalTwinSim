import type { TowerAnatomy, TowerRegion, RegionKind } from "../types";

// Data-driven renderer for the tower and its surroundings: draws whatever
// regions the backend sends, so a different server is data (anatomy.py), not
// code. The `active` set lights regions up during playback. Three things are
// derived from region kinds, never hard-coded: the chassis outline (the box
// around everything that is not the room or the socket), a power cord from
// the wall socket to each supply (lit only while that supply has AC), and
// the air path from the room, through the fan wall, back to the room (drawn
// only while the fans turn).

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  room: { fill: "#141c26", stroke: "#2c3a4d", text: "#7f93ad" },
  outlet: { fill: "#33301a", stroke: "#7a7030", text: "#d6c860" },
  storage: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  raid: { fill: "#1f2a2e", stroke: "#3f5a66", text: "#7aa5b5" },
  cooling: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  cpu: { fill: "#2b1f14", stroke: "#6b4a2b", text: "#e0a868" },
  memory: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  management: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  network: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  expansion: { fill: "#1a2233", stroke: "#3a4a6b", text: "#7a90c0" },
  boot: { fill: "#2a1f2e", stroke: "#5a4066", text: "#b07ac0" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  room: "#1f2f44",
  outlet: "#575020",
  storage: "#3a2a4a",
  raid: "#2f454d",
  cooling: "#1d4a45",
  cpu: "#4a3318",
  memory: "#3a3355",
  power: "#4a2a24",
  management: "#1d4555",
  network: "#24452e",
  expansion: "#283655",
  boot: "#45304a",
};

// The kinds that are the building, not the server.
const BUILDING_KINDS: RegionKind[] = ["room", "outlet"];
const CHASSIS_PAD = 1.1;

export function TowerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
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
}) {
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
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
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
      {/* Orientation: side view, panel off, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        FRONT — room air in, drive bay, fan wall
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — supplies, ports, room air out, wall socket
      </text>
    </svg>
  );
}
