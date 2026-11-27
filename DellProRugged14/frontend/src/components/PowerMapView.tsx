import type { LaptopAnatomy, BoardRegion, RegionKind } from "../types";

// Data-driven power-map renderer: draws whatever regions the backend sends,
// so the layout is data (anatomy.py), not code. The connectors are derived
// from region kinds: every bay and every load gets a line to the one bus, and
// nothing else is joined, which is the drawing's whole argument. The `active`
// set lights regions during shift playback; `bays` (optional) says what sits
// in each bay so an open bay is drawn open.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

export interface BayLook {
  pack: string | null;
  wh: number;
}

const LOAD_KINDS: RegionKind[] = ["cpu", "memory", "storage", "display", "radio"];

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  battery: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  latch: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  bus: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  selector: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  charger: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  cpu: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  storage: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  display: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  radio: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  battery: "#1f4a33",
  latch: "#4a3d18",
  bus: "#3a3355",
  selector: "#4a2a24",
  charger: "#2f3a4a",
  cpu: "#4a3018",
  memory: "#3a2a4a",
  storage: "#2e3370",
  display: "#2a3a55",
  radio: "#1d4555",
};

function bayKey(id: string): "left" | "right" | null {
  if (id === "bay-left") return "left";
  if (id === "bay-right") return "right";
  return null;
}

export function PowerMapView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  bays,
  packWhFull = 53.5,
}: {
  anatomy: LaptopAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // What sits in each bay at this step. Omitted on the static pages, where
  // both bays are drawn filled.
  bays?: { left: BayLook; right: BayLook };
  packWhFull?: number;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: BoardRegion) => r.x + MARGIN;
  const ry = (r: BoardRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const bus = anatomy.regions.find((r) => r.kind === "bus") ?? null;
  const busLit = bus ? (active?.has(bus.id) ?? false) : false;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} power map: two battery bays feeding one bus, with every load on the far side of it`}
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
      {/* Connectors: each load down to the bus, each bay up to the bus. */}
      {bus &&
        anatomy.regions.map((r) => {
          const isLoad = LOAD_KINDS.includes(r.kind);
          const isBay = r.kind === "battery";
          if (!isLoad && !isBay) return null;
          const key = bayKey(r.id);
          const open = isBay && key !== null && bays ? bays[key].pack === null : false;
          const live = (active?.has(r.id) ?? false) && (isBay || busLit);
          const cx = rx(r) + r.w / 2;
          const y1 = isLoad ? ry(r) + r.h : ry(r);
          const y2 = isLoad ? bus.y + MARGIN : bus.y + bus.h + MARGIN;
          const look = regionLook?.(r.id);
          return (
            <line
              key={`link-${r.id}`}
              className="bus-link"
              x1={cx}
              y1={y1}
              x2={cx}
              y2={y2}
              stroke={live ? "var(--accent)" : "#34465e"}
              strokeWidth={live ? 0.7 : 0.3}
              strokeDasharray={open ? "0.8 0.8" : undefined}
              opacity={(open ? 0.35 : 1) * (look?.opacity ?? 1)}
            />
          );
        })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const key = bayKey(r.id);
        const bay = key && bays ? bays[key] : null;
        const open = bay !== null && bay.pack === null;
        const label = bay
          ? open
            ? "Bay open"
            : `Pack ${bay.pack} · ${bay.wh.toFixed(1)} Wh`
          : r.label;
        const len = label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!label && r.h > 3.4 && hSize >= 0.9;
        const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 0.9;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        const frac = bay && !open ? Math.max(0, Math.min(1, bay.wh / packWhFull)) : 0;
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
              fill={open ? "#0d1420" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={open ? "#5a6b82" : stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
              strokeDasharray={open ? "1.2 0.8" : undefined}
            />
            {bay && !open && (
              <g className="bay-charge">
                <rect
                  x={rx(r) + 2}
                  y={ry(r) + r.h - 6}
                  width={r.w - 4}
                  height={3}
                  rx={0.5}
                  fill="#0d1420"
                  stroke={style.stroke}
                  strokeWidth={0.2}
                />
                <rect
                  x={rx(r) + 2}
                  y={ry(r) + r.h - 6}
                  width={(r.w - 4) * frac}
                  height={3}
                  rx={0.5}
                  fill={isActive ? "var(--accent)" : style.text}
                />
                <text
                  x={rx(r) + r.w / 2}
                  y={ry(r) + r.h - 8}
                  textAnchor="middle"
                  fill={style.text}
                  fontSize={1.5}
                >
                  {isActive ? "feeding the bus" : "seated, waiting"}
                </text>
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
                {label}
              </text>
            )}
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6.5 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={open ? "#8a9ab5" : isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {label}
              </text>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ABOVE THE BUS — everything that uses power
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        BELOW THE BUS — two bays, either can be opened
      </text>
    </svg>
  );
}
