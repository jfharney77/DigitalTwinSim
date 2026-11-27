import type { DpuAnatomy, DpuRegion, InfraTask, RegionKind } from "../types";

// Data-driven map of a server and its DPU: draws whatever regions the backend
// sends, so the layout is data (anatomy.py), not code. The host and DPU
// outlines are derived from each region's `zone` field, and the connectors
// are derived from region *kinds*: the host stack, the one PCIe link across
// the boundary, the DPU's own computer, the packet path out to the network,
// and the operator's out-of-band path in. A connector is drawn heavy only
// while both of its ends are lit.
//
// Tasks (the trace's ledger of which infrastructure work runs where) are
// drawn as small pills inside the region that runs them, so the reader can
// see that every pill is right of the link.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const ZONE_PAD = 1.3;

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  workload: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  hostos: { fill: "#1c2436", stroke: "#3f5078", text: "#8fa2d0" },
  hostcpu: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  hostmemory: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  platformbmc: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  link: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  functions: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  armcores: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  dpumemory: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  dpuos: { fill: "#17301c", stroke: "#356b3d", text: "#6cc07a" },
  pipeline: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  dpubmc: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  ports: { fill: "#262c36", stroke: "#5a6678", text: "#a4b0c2" },
  oobport: { fill: "#262c36", stroke: "#5a6678", text: "#a4b0c2" },
  network: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  operator: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  workload: "#2f3a4a",
  hostos: "#2a3760",
  hostcpu: "#3a2a4a",
  hostmemory: "#4a2a4a",
  platformbmc: "#1d4555",
  link: "#4a3d18",
  functions: "#24425e",
  armcores: "#1f4a33",
  dpumemory: "#1d4a45",
  dpuos: "#24502c",
  pipeline: "#4a3018",
  dpubmc: "#1d4555",
  ports: "#3a4454",
  oobport: "#3a4454",
  network: "#2f3a4a",
  operator: "#2f3a4a",
};

type EdgePath = "host" | "cross" | "dpu" | "wire" | "mgmt";

// Which kinds are wired to which.
const EDGES: { from: RegionKind; to: RegionKind; path: EdgePath }[] = [
  { from: "workload", to: "hostos", path: "host" },
  { from: "hostos", to: "hostcpu", path: "host" },
  { from: "hostos", to: "hostmemory", path: "host" },
  { from: "hostos", to: "link", path: "cross" },
  { from: "link", to: "functions", path: "cross" },
  { from: "functions", to: "pipeline", path: "dpu" },
  { from: "armcores", to: "dpuos", path: "dpu" },
  { from: "dpumemory", to: "dpuos", path: "dpu" },
  { from: "dpuos", to: "pipeline", path: "dpu" },
  { from: "pipeline", to: "ports", path: "wire" },
  { from: "ports", to: "network", path: "wire" },
  { from: "dpubmc", to: "oobport", path: "mgmt" },
  { from: "dpuos", to: "oobport", path: "mgmt" },
  { from: "oobport", to: "operator", path: "mgmt" },
];

const EDGE_COLOR: Record<EdgePath, string> = {
  host: "#8fa2d0",
  cross: "#c9a94f",
  dpu: "#5ab585",
  wire: "#c98a4f",
  mgmt: "#4fa0c9",
};

// Software tasks occupy cores; hardware tasks occupy none.
const TASK_STYLE = {
  software: { fill: "#143320", stroke: "#5ab585", text: "#b4e6c8" },
  hardware: { fill: "#40330f", stroke: "#c9a94f", text: "#ecd58a" },
};

const TASK_SHORT: Record<string, string> = {
  "policy-agent": "agents",
  "vswitch-control": "vswitch control",
  "storage-emulation": "storage",
  overlay: "overlay",
  firewall: "firewall",
  encryption: "encryption",
};

function connectors(regions: DpuRegion[]) {
  const out: { a: DpuRegion; b: DpuRegion; path: EdgePath }[] = [];
  for (const e of EDGES) {
    for (const a of regions.filter((r) => r.kind === e.from)) {
      for (const b of regions.filter((r) => r.kind === e.to)) {
        out.push({ a, b, path: e.path });
      }
    }
  }
  return out;
}

// Join two boxes edge to edge: vertically where they share a span of x
// (stacked blocks), horizontally otherwise.
function ends(a: DpuRegion, b: DpuRegion) {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const x0 = Math.max(a.x, b.x);
  const x1 = Math.min(a.x + a.w, b.x + b.w);
  if (x1 - x0 > 1) {
    const [top, bottom] = a.y <= b.y ? [a, b] : [b, a];
    const x = (x0 + x1) / 2;
    return { x1: x, y1: top.y + top.h, x2: x, y2: bottom.y };
  }
  const [l, r] = a.x <= b.x ? [a, b] : [b, a];
  const y1 = clamp(r.y + r.h / 2, l.y + 0.8, l.y + l.h - 0.8);
  const y2 = clamp(l.y + l.h / 2, r.y + 0.8, r.y + r.h - 0.8);
  return { x1: l.x + l.w, y1, x2: r.x, y2 };
}

function zoneBoxes(regions: DpuRegion[]) {
  const boxes = new Map<string, { x0: number; y0: number; x1: number; y1: number }>();
  for (const r of regions) {
    if (r.zone !== "host" && r.zone !== "dpu") continue;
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

export function DpuView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  tasks,
  hostile,
}: {
  anatomy: DpuAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The trace's task ledger at the current step: which work runs where.
  tasks?: InfraTask[];
  // True while the trace says root on the host has turned on the card.
  hostile?: boolean;
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: DpuRegion) => r.x + MARGIN;
  const ry = (r: DpuRegion) => r.y + MARGIN;
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const held = new Map<string, InfraTask[]>();
  for (const t of tasks ?? []) {
    held.set(t.regionId, [...(held.get(t.regionId) ?? []), t]);
  }

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name} map: the host on the left, the DPU with its own Arm cores, memory and operating system on the right, one PCIe link between them, the network and the operator beyond the DPU`}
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
      {zoneBoxes(anatomy.regions).map(([zone, b]) => {
        const bad = zone === "host" && hostile;
        return (
          <g key={zone} className="zone-outline">
            <rect
              x={b.x0 + MARGIN - ZONE_PAD}
              y={b.y0 + MARGIN - ZONE_PAD}
              width={b.x1 - b.x0 + 2 * ZONE_PAD}
              height={b.y1 - b.y0 + 2 * ZONE_PAD}
              rx={1.2}
              fill={bad ? "#1f1418" : "#111a28"}
              stroke={bad ? "#d0607a" : "#34465e"}
              strokeWidth={bad ? 0.45 : 0.3}
              strokeDasharray="1 0.6"
            />
            <text
              x={b.x0 + MARGIN - ZONE_PAD + 0.6}
              y={b.y0 + MARGIN - ZONE_PAD - 0.4}
              fill={bad ? "#d0607a" : "#5a6b82"}
              fontSize={1.2}
              letterSpacing={0.2}
            >
              {zone === "host"
                ? bad
                  ? "HOST — ROOT, HOSTILE"
                  : "HOST"
                : "DPU"}
            </text>
          </g>
        );
      })}
      {connectors(anatomy.regions).map(({ a, b, path }) => {
        const live = (active?.has(a.id) ?? false) && (active?.has(b.id) ?? false);
        const p = ends(a, b);
        const ghost =
          regionLook && (regionLook(a.id).opacity < 0.5 || regionLook(b.id).opacity < 0.5);
        return (
          <line
            key={`${a.id}-${b.id}`}
            className={live ? "dpu-edge dpu-edge-live" : "dpu-edge"}
            x1={p.x1 + MARGIN}
            y1={p.y1 + MARGIN}
            x2={p.x2 + MARGIN}
            y2={p.y2 + MARGIN}
            stroke={live ? EDGE_COLOR[path] : "#2a3648"}
            strokeWidth={live ? 0.45 : 0.2}
            strokeDasharray={live ? undefined : "0.8 0.6"}
            opacity={ghost ? 0.25 : 1}
          />
        );
      })}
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
        const pills = held.get(r.id) ?? [];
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
            {pills.map((t, i) => {
              // One row of pills along the bottom of the block.
              const c = t.cores > 0 ? TASK_STYLE.software : TASK_STYLE.hardware;
              const ph = 1.7;
              const gap = 0.5;
              const pw = (r.w - 1.4 - gap * (pills.length - 1)) / pills.length;
              const px = rx(r) + 0.7 + i * (pw + gap);
              const py = ry(r) + r.h - ph - 0.8;
              const short = TASK_SHORT[t.id] ?? t.label;
              return (
                <g key={t.id} className="task-pill">
                  <title>{`${t.label}: ${
                    t.cores > 0 ? `${t.cores} cores here` : "done in hardware, no cores"
                  }`}</title>
                  <rect
                    x={px}
                    y={py}
                    width={pw}
                    height={ph}
                    rx={0.85}
                    fill={c.fill}
                    stroke={c.stroke}
                    strokeWidth={0.18}
                  />
                  <text
                    x={px + pw / 2}
                    y={py + 1.2}
                    textAnchor="middle"
                    fill={c.text}
                    fontSize={Math.min(1.05, (pw - 0.6) / (short.length * 0.58))}
                  >
                    {short}
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        HOST — the tenant's, with root
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        DPU — the operator's own computer
      </text>
    </svg>
  );
}
