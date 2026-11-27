import type { LakehouseAnatomy, LakehouseRegion, RegionKind } from "../types";

// Data-driven query-path renderer: draws whatever regions the backend sends,
// so a bigger cluster or another source is data (anatomy.py), not code. The
// links are all derived from region kinds: client to coordinator, the
// coordinator's dashed control lines to every worker, and each worker's scan
// path across the network strip to every source.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  client: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  coordinator: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  catalog: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  worker: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  ghost: { fill: "#0d1420", stroke: "#4a5a72", text: "#6b7c94" },
  network: { fill: "#161c2a", stroke: "#2b3950", text: "#6b7c94" },
  lake: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  objectstore: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  database: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  files: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  client: "#4a3d18",
  coordinator: "#2e3370",
  catalog: "#1d4555",
  worker: "#1d3a66",
  ghost: "#2a2233",
  network: "#1f2a40",
  lake: "#24452e",
  objectstore: "#1d4a45",
  database: "#3a3355",
  files: "#4a2a24",
};

const SCAN_SOURCE_KINDS: RegionKind[] = ["lake", "database", "files"];

export function QueryPathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: LakehouseAnatomy;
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
}) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: LakehouseRegion) => r.x + MARGIN;
  const ry = (r: LakehouseRegion) => r.y + MARGIN;

  const cy = (r: LakehouseRegion) => ry(r) + r.h / 2;

  const one = (k: RegionKind) => anatomy.regions.find((r) => r.kind === k);
  const client = one("client");
  const coordinator = one("coordinator");
  const catalog = one("catalog");
  const workers = anatomy.regions.filter((r) => r.kind === "worker");
  const scanSources = anatomy.regions.filter((r) =>
    SCAN_SOURCE_KINDS.includes(r.kind),
  );
  const lit = (r?: LakehouseRegion) => !!r && (active?.has(r.id) ?? false);
  const workersLit = workers.some((w) => lit(w));

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: LakehouseRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
    const isStrip = r.kind === "network";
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
          // The network strip sits over the scan paths, translucent, so the
          // paths show through it and its label stays readable.
          fillOpacity={isStrip ? 0.8 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The copy that is never made is always drawn dashed.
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

  return (
    <svg
      viewBox={viewBox}
      role="img"
      aria-label={`${anatomy.name}: query-path map`}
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

      {/* The asking side: client to coordinator, coordinator to catalog. */}
      <g stroke="#2b3950" strokeWidth={0.25} fill="none">
        {client && coordinator && (
          <line
            x1={rx(client) + client.w}
            y1={cy(client)}
            x2={rx(coordinator)}
            y2={cy(coordinator)}
            stroke={lit(client) && lit(coordinator) ? "#c9a94f" : "#2b3950"}
            strokeWidth={lit(client) && lit(coordinator) ? 0.45 : 0.25}
          />
        )}
        {coordinator && catalog && (
          <line
            x1={rx(coordinator) + coordinator.w / 2}
            y1={ry(coordinator) + coordinator.h}
            x2={rx(catalog) + catalog.w / 2}
            y2={ry(catalog)}
            stroke={lit(coordinator) && lit(catalog) ? "#4fa0c9" : "#2b3950"}
          />
        )}
      </g>
      {/* Control: the coordinator schedules every worker. Dashed, because
          plans and splits travel here, never table data. */}
      {coordinator && (
        <g
          stroke={lit(coordinator) && workersLit ? "#8f7fff" : "#2b3950"}
          strokeWidth={0.22}
          strokeDasharray="0.9 0.7"
          fill="none"
        >
          {workers.map((w) => (
            <line
              key={`ctl-${w.id}`}
              x1={rx(coordinator) + coordinator.w}
              y1={cy(coordinator)}
              x2={rx(w)}
              y2={cy(w)}
            />
          ))}
        </g>
      )}
      {/* Scan paths: every worker to every source, across the network
          strip. A path is drawn heavy only while that source is being read. */}
      <g fill="none">
        {scanSources.map((src) => {
          const busy = lit(src) && workersLit;
          return workers.map((w) => (
            <line
              key={`${w.id}-${src.id}`}
              x1={rx(w) + w.w}
              y1={cy(w)}
              x2={rx(src)}
              y2={cy(src)}
              stroke={busy ? KIND_STYLE[src.kind].text : "#232e42"}
              strokeWidth={busy ? 0.4 : 0.18}
              opacity={busy ? 0.9 : 0.7}
            />
          ));
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        ← ENGINE: STORES NOTHING
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        DATA WHERE IT LIVES →
      </text>
    </svg>
  );
}
