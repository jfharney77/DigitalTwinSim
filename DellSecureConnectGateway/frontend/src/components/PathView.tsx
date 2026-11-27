import type { Flow, GatewayMap, MapRegion, RegionKind } from "../types";

// Data-driven map renderer: draws whatever regions and flows the backend
// sends, so the layout is data (anatomy.py), not code. Zone outlines are
// derived from each region's `zone` field. Every flow is drawn as an arrow
// from the region that opens it to the region that accepts it, so the
// direction of each connection is visible in the drawing. Flows in use at
// the current step are drawn heavy; the ones that cross the firewall carry
// their port label where they cross.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const TILE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  site: "CUSTOMER SITE",
  gateway: "SECURE CONNECT GATEWAY",
  dell: "DELL SUPPORT BACKEND",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  admin: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  policy: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  bmc: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  device: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  policycache: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  audit: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  listener: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  collector: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  comms: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  remote: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  firewall: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  ingest: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  casework: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  broker: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  logistics: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  relay: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  portal: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  agent: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  admin: "#4a2a4a",
  policy: "#4a3018",
  bmc: "#1d4555",
  device: "#2f3a4a",
  policycache: "#4a3d18",
  audit: "#3a2a4a",
  listener: "#2a3a55",
  collector: "#2a3a55",
  comms: "#24425e",
  remote: "#2e3370",
  firewall: "#4a2a24",
  ingest: "#1d4a45",
  casework: "#1f4a33",
  broker: "#3a3355",
  logistics: "#4a3d18",
  relay: "#2e3370",
  portal: "#2f3a4a",
  agent: "#4a2a4a",
};

function tileBoxes(regions: MapRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone === "boundary") continue;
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

const clamp = (v: number, lo: number, hi: number) => Math.min(Math.max(v, lo), hi);

// Where a flow's arrow leaves its source and meets its target: the facing
// edges of the two boxes, kept level where the boxes overlap vertically.
function flowLine(s: MapRegion, t: MapRegion) {
  if (t.x >= s.x + s.w || t.x + t.w <= s.x) {
    const right = t.x >= s.x + s.w;
    const y1 = clamp(t.y + t.h / 2, s.y + 1, s.y + s.h - 1);
    const y2 = clamp(y1, t.y + 1, t.y + t.h - 1);
    return {
      x1: right ? s.x + s.w : s.x,
      y1,
      x2: right ? t.x : t.x + t.w,
      y2,
    };
  }
  const down = t.y >= s.y + s.h;
  const x1 = clamp(t.x + t.w / 2, s.x + 1, s.x + s.w - 1);
  const x2 = clamp(x1, t.x + 1, t.x + t.w - 1);
  return {
    x1,
    y1: down ? s.y + s.h : s.y,
    x2,
    y2: down ? t.y : t.y + t.h,
  };
}

function arrowHead(x1: number, y1: number, x2: number, y2: number, size: number) {
  const a = Math.atan2(y2 - y1, x2 - x1);
  const p = (da: number) =>
    `${x2 - size * Math.cos(a + da)} ${y2 - size * Math.sin(a + da)}`;
  return `M ${x2} ${y2} L ${p(0.45)} L ${p(-0.45)} Z`;
}

export function PathView({
  anatomy,
  active,
  activeFlows,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: GatewayMap;
  active?: Set<string>;
  // Flow ids in use at the current trace step.
  activeFlows?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const firewall = anatomy.regions.find((r) => r.kind === "firewall");
  const crosses = (f: Flow) => {
    const s = byId.get(f.source);
    const t = byId.get(f.target);
    return !!s && !!t && (s.zone === "dell") !== (t.zone === "dell");
  };

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name}: the customer's site, the gateway, the firewall and Dell's support backend. Every connection across the firewall is drawn from the gateway towards Dell.`}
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
      {tileBoxes(anatomy.regions).map(([tile, b]) => (
        <g key={tile} className="tile-outline">
          <rect
            x={b.x0 + MARGIN - TILE_PAD}
            y={b.y0 + MARGIN - TILE_PAD}
            width={b.x1 - b.x0 + 2 * TILE_PAD}
            height={b.y1 - b.y0 + 2 * TILE_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - TILE_PAD + 0.6}
            y={b.y0 + MARGIN - TILE_PAD - 0.4}
            fill="#5a6b82"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[tile] ?? tile.toUpperCase()}
          </text>
        </g>
      ))}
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
                dominantBaseline="middle"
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
      <g className="flows" pointerEvents="none">
        {anatomy.flows.map((f) => {
          const s = byId.get(f.source);
          const t = byId.get(f.target);
          if (!s || !t) return null;
          const l = flowLine(s, t);
          const x1 = l.x1 + MARGIN;
          const y1 = l.y1 + MARGIN;
          const x2 = l.x2 + MARGIN;
          const y2 = l.y2 + MARGIN;
          const on = activeFlows?.has(f.id) ?? false;
          const crossing = crosses(f);
          const colour = on ? "var(--accent)" : "#3d4f68";
          // The label sits where the arrow passes the firewall.
          const fx = firewall ? firewall.x + firewall.w / 2 + MARGIN : (x1 + x2) / 2;
          const fy = y1 + ((y2 - y1) * (fx - x1)) / (x2 - x1 || 1);
          return (
            <g key={f.id} className={on ? "flow flow-active" : "flow"}>
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke={colour}
                strokeWidth={on ? (crossing ? 0.6 : 0.4) : 0.15}
                strokeDasharray={on ? undefined : "0.6 0.6"}
              />
              <path d={arrowHead(x1, y1, x2, y2, on ? 1.6 : 1)} fill={colour} />
              {on && crossing && (
                <text
                  x={fx}
                  y={fy - 0.9}
                  textAnchor="middle"
                  fill="var(--accent)"
                  fontSize={1.25}
                  letterSpacing={0.1}
                  paintOrder="stroke"
                  stroke="#0d1420"
                  strokeWidth={0.5}
                >
                  {f.label}
                </text>
              )}
            </g>
          );
        })}
      </g>
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the customer: opens every connection
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — Dell: answers, never calls
      </text>
    </svg>
  );
}
