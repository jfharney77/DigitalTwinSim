import type { PipelineAnatomy, PipelineRegion, RegionKind } from "../types";

// Data-driven pipeline map: draws whatever regions and wires the backend
// sends, so the layout is data (anatomy.py), not code. The GPU and ledger
// outlines are derived from each region's `zone` field and the connectors
// from the anatomy's `wires`. A connector is drawn heavy only while both of
// its ends are lit. The ledger strip's regions carry the pixel counts of the
// current trace step (`regionText`), so the 1 : 3 : 12 of the drawing and
// the numbers of the ledger sit on top of each other.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const ZONE_LABEL: Record<string, string> = {
  gpu: "GRAPHICS CARD",
  ledger: "ONE RENDERED-FRAME INTERVAL ON THE PANEL — TO SCALE",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  engine: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  input: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  render: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  buffer: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  model: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  history: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  pacing: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  compute: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  memory: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  display: { fill: "#10161f", stroke: "#34465e", text: "#6f8098" },
  rendered: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  upscaled: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  generated: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  slots: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  sample: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  engine: "#2f3a4a",
  input: "#4a3d18",
  render: "#24452e",
  buffer: "#24425e",
  model: "#2e3370",
  history: "#3a2a4a",
  pacing: "#1d4555",
  compute: "#4a2a4a",
  memory: "#4a3018",
  display: "#1c2a3d",
  rendered: "#2f6a41",
  upscaled: "#2e3370",
  generated: "#3f2a58",
  slots: "#1d4555",
  sample: "#6b5720",
};

const EDGE_COLOR: Record<string, string> = {
  frames: "#8f8fe0",
  data: "#7aa6d0",
  input: "#c9a94f",
  control: "#8a9ab5",
  compute: "#c07ac0",
};

function connectors(anatomy: PipelineAnatomy) {
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const out: { a: PipelineRegion; b: PipelineRegion; path: string }[] = [];
  for (const w of anatomy.wires ?? []) {
    const a = byId.get(w.a);
    const b = byId.get(w.b);
    if (a && b) out.push({ a, b, path: w.path });
  }
  return out;
}

// Join two boxes edge to edge: vertically when one sits above the other,
// horizontally otherwise.
function ends(a: PipelineRegion, b: PipelineRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const overlapX = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
  if (overlapX > 0) {
    const [t, u] = a.y <= b.y ? [a, b] : [b, a];
    const x = Math.max(a.x, b.x) + overlapX / 2;
    return { x1: x, y1: t.y + t.h, x2: x, y2: u.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: PipelineRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (!(r.zone in ZONE_LABEL)) continue;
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

export function PipelineView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  regionText,
}: {
  anatomy: PipelineAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // Trace mode: a second line to print inside a region (pixel counts).
  regionText?: Record<string, string>;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: PipelineRegion) => r.x + MARGIN;
  const ry = (r: PipelineRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} pipeline map`}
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
            y={b.y0 + MARGIN - ZONE_PAD - 0.5}
            fill="#5a6b82"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {ZONE_LABEL[zone]}
          </text>
        </g>
      ))}
      {connectors(anatomy).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={EDGE_COLOR[path] ?? "#5a6b82"}
            strokeWidth={live ? 0.5 : 0.22}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.15 : live ? 0.95 : 0.4}
          />
        );
      })}
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = selected === r.id;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const stroke = isSel ? "var(--accent)" : isActive ? style.text : style.stroke;
        const textFill = isSel ? "var(--accent)" : style.text;
        const fontSize = Math.min(1.5, Math.max(0.95, (r.w - 1) / (r.label.length * 0.56)));
        // A short region has no room for a second line: join it to the label.
        const extra = isActive ? regionText?.[r.id] : undefined;
        const second = r.h >= 5 ? extra : undefined;
        const label = extra && !second ? `${r.label} · ${extra}` : r.label;
        const midY = ry(r) + r.h / 2;
        return (
          <g
            key={r.id}
            className={`region${isActive ? " region-active" : ""}`}
            data-region={r.id}
            style={{ cursor: onSelect ? "pointer" : "default" }}
            opacity={look?.opacity}
            transform={look ? `translate(${look.dx} ${look.dy})` : undefined}
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(r.id);
            }}
            onMouseMove={
              onHover ? (e) => onHover(r.id, e.clientX, e.clientY) : undefined
            }
            onMouseLeave={onHover ? () => onHover(null, 0, 0) : undefined}
          >
            <rect
              x={rx(r)}
              y={ry(r)}
              width={r.w}
              height={r.h}
              rx={0.6}
              fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive ? 0.5 : 0.25}
            />
            <text
              x={rx(r) + r.w / 2}
              y={second ? midY - 0.2 : midY + fontSize * 0.35}
              textAnchor="middle"
              fill={textFill}
              fontSize={fontSize}
              letterSpacing={0.1}
            >
              {label}
            </text>
            {second && (
              <text
                className="region-count"
                x={rx(r) + r.w / 2}
                y={midY + 1.6}
                textAnchor="middle"
                fill="#d5dbe6"
                fontSize={Math.min(1.25, fontSize)}
                letterSpacing={0.08}
              >
                {second}
              </text>
            )}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        GAME AND INPUT — read once per rendered frame
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        PANEL — shows what it is sent
      </text>
    </svg>
  );
}
