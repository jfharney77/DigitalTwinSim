import type { FabricAnatomy, FabricRegion, FabricState, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// SanView: a data-driven renderer for the two-fabric SAN. It draws whatever
// regions the backend sends; the cables are derived from region kinds: every
// host and every array runs one cable to EACH switch, fabric A in one colour
// and fabric B in the other. Each switch is drawn with 24 port cells in two
// rows of twelve, the cells past the licence dim. With a trace step, a cell
// is lit when its port is online, and a cable to an offline port is dashed.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Cabling order, the same on both switches (backend engine.py PORT_OF):
// arrays first, then hosts.
const PORT_OF: Record<string, number> = {
  "array-1": 1,
  "array-2": 2,
  "host-1": 3,
  "host-2": 4,
  "host-3": 5,
  "host-4": 6,
  "host-5": 7,
  "host-6": 8,
  "host-7": 9,
};
const FABRIC_COLOUR: Record<string, string> = { "switch-a": "#4f7cff", "switch-b": "#c9a94f" };

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["host", "switch", "power", "license", "ghost", "storage"];
const KIND_STYLE = kindStyles(KINDS);
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  state,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step, for which ports are online and licensed. Undefined (the
  // anatomy and catalog pages) draws every cable in its fabric colour.
  state?: FabricState | null;
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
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
  const rx = (r: FabricRegion) => r.x + MARGIN;
  const ry = (r: FabricRegion) => r.y + MARGIN;
  const mid = (r: FabricRegion) => rx(r) + r.w / 2;

  const switches = anatomy.regions.filter((r) => r.kind === "switch");
  const devices = anatomy.regions.filter((r) => r.kind === "host" || r.kind === "storage");
  const licensed = state?.portsLicensed ?? 8;
  const online = (sw: string): Set<number> | undefined =>
    state ? new Set(sw === "switch-a" ? state.onlinePortsA : state.onlinePortsB) : undefined;

  // Port cell n (1..24) of a switch: two rows of twelve.
  const cell = (sw: FabricRegion, n: number) => {
    const col = (n - 1) % 12;
    const row = Math.floor((n - 1) / 12);
    const w = (sw.w - 2.4) / 12;
    return { x: rx(sw) + 1.2 + col * w, y: ry(sw) + 4.6 + row * 4, w: w - 0.5, h: 3.2 };
  };

  // A cable's look: its fabric colour; dashed and dim when its port is offline.
  const cable = (sw: string, port: number) => {
    const on = online(sw);
    const colour = FABRIC_COLOUR[sw] ?? "#6b7c94";
    if (!on) return { stroke: colour, dash: undefined, width: 0.25, opacity: 0.7 };
    return on.has(port)
      ? { stroke: colour, dash: undefined, width: 0.32, opacity: 1 }
      : { stroke: colour, dash: "0.9 0.9", width: 0.2, opacity: 0.45 };
  };

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.95;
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
            ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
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
          fillOpacity={r.kind === "ghost" ? 0.2 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          strokeDasharray={r.kind === "ghost" ? "0.6 0.6" : r.kind === "license" ? "1.2 0.9" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.kind === "switch" ? 2.9 : r.h < 9 ? r.h / 2 + fontSize * 0.35 : 2.8)}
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

  return (
    <MapFrame map={a11yMap}>
      <svg
        {...a11yMap.svgProps}
        viewBox={viewBox}
        aria-label={`${anatomy.name} map`}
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

        {/* The lesson: every host and every array has one cable to EACH switch. */}
        <g fill="none">
          {devices.map((d) =>
            switches.map((sw) => {
              const port = PORT_OF[d.id];
              if (!port) return null;
              const c = cable(sw.id, port);
              const p = cell(sw, port);
              const fromTop = d.kind === "host";
              return (
                <line
                  key={`${d.id}-${sw.id}`}
                  className={`cable cable-${sw.id}`}
                  x1={mid(d)}
                  y1={fromTop ? ry(d) + d.h : ry(d)}
                  x2={p.x + p.w / 2}
                  y2={fromTop ? ry(sw) : ry(sw) + sw.h}
                  stroke={c.stroke}
                  strokeOpacity={c.opacity}
                  strokeWidth={c.width}
                  strokeDasharray={c.dash}
                />
              );
            }),
          )}
        </g>

        {anatomy.regions.map(renderRegion)}

        {/* The faceplate: 24 port cells per switch, licensed ones brighter. */}
        <g pointerEvents="none" aria-hidden="true">
          {switches.map((sw) => {
            const on = online(sw.id);
            return Array.from({ length: 24 }, (_, i) => i + 1).map((n) => {
              const p = cell(sw, n);
              const lic = n <= licensed;
              const up = on?.has(n) ?? false;
              return (
                <rect
                  key={`${sw.id}-port-${n}`}
                  className={up ? "port port-online" : lic ? "port port-licensed" : "port port-dark"}
                  x={p.x}
                  y={p.y}
                  width={p.w}
                  height={p.h}
                  rx={0.2}
                  fill={up ? FABRIC_COLOUR[sw.id] : lic ? "#3a4a63" : "#161e2a"}
                  stroke={lic ? "#5a6b84" : "#2a3444"}
                  strokeWidth={0.12}
                />
              );
            });
          })}
        </g>

        <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
          FABRIC A · BLUE
        </text>
        <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
          FABRIC B · GOLD · NEVER JOINED
        </text>
      </svg>
    </MapFrame>
  );
}
