import type { BoardRegion, LaptopAnatomy, RegionKind } from "../types";

// Data-driven management-map renderer: draws whatever regions the backend
// sends, so the layout is data (anatomy.py), not code. The two bands of the
// laptop are outlined from each region's `zone`, and the active management
// path is drawn as a line through the centres of its hops, taken from
// `anatomy.paths`. The `active` set lights regions during playback.

const MARGIN = 2.5; // outline padding, in the anatomy's own units
const BAND_PAD = 1.3;
const CHASSIS_PAD = 2.3;

const BAND_LABEL: Record<string, string> = {
  host: "HOST — NEEDS WINDOWS TO BE MANAGED",
  standby: "ALWAYS ON — NEEDS ONLY POWER",
};

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  console: { fill: "#1f2630", stroke: "#435266", text: "#8a9ab5" },
  server: { fill: "#1c1f3f", stroke: "#4a4f99", text: "#8f8fe0" },
  network: { fill: "#1a2230", stroke: "#3a4a66", text: "#8aa0c0" },
  radio: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  wwan: { fill: "#2e1a2e", stroke: "#664066", text: "#c07ac0" },
  cpu: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  memory: { fill: "#241a2e", stroke: "#5a4080", text: "#a07ac9" },
  os: { fill: "#1a2a3a", stroke: "#3a5a7a", text: "#7aa6d0" },
  storage: { fill: "#2b1d12", stroke: "#6b4a2b", text: "#c98a4f" },
  panel: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  me: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  flash: { fill: "#152a1f", stroke: "#2e6647", text: "#5ab585" },
  power: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  supply: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  battery: { fill: "#22261a", stroke: "#56603a", text: "#a3b06a" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  console: "#2f3a4a",
  server: "#2e3370",
  network: "#2a3a55",
  radio: "#1d4555",
  wwan: "#4a2a4a",
  cpu: "#4a3d18",
  memory: "#3a2a4a",
  os: "#24425e",
  storage: "#4a3018",
  panel: "#3a3355",
  me: "#24452e",
  flash: "#1f4a33",
  power: "#4a2a24",
  supply: "#1d4a45",
  battery: "#3a4226",
};

const PATH_COLOR = { "in-band": "#7ab8f0", "out-of-band": "#5fe0a0" } as const;

type Box = { x0: number; y0: number; x1: number; y1: number };

function boundsOf(regions: BoardRegion[]): Box | null {
  if (regions.length === 0) return null;
  return {
    x0: Math.min(...regions.map((r) => r.x)),
    y0: Math.min(...regions.map((r) => r.y)),
    x1: Math.max(...regions.map((r) => r.x + r.w)),
    y1: Math.max(...regions.map((r) => r.y + r.h)),
  };
}

// Anchor points for a path: each hop's centre, except that a tall column
// (the router, the radio, the screen) is entered at the height the line
// arrives at, so the route stays level across it.
function pathPoints(regions: BoardRegion[], hops: string[]): [number, number][] {
  const byId = new Map(regions.map((r) => [r.id, r]));
  const pts: [number, number][] = [];
  let prevY: number | null = null;
  hops.forEach((id, i) => {
    const r = byId.get(id);
    if (!r) return;
    let y = r.y + r.h / 2;
    if (r.h > 30) {
      const next = byId.get(hops[i + 1] ?? "");
      const want: number =
        next && next.h <= 30 ? next.y + next.h / 2 : prevY ?? y;
      y = Math.min(Math.max(want, r.y + 2), r.y + r.h - 2);
    }
    pts.push([r.x + r.w / 2, y]);
    prevY = y;
  });
  return pts;
}

export function PathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
  pathId,
}: {
  anatomy: LaptopAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The management path in use at this step (an id in anatomy.paths).
  pathId?: string | null;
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

  const chassis = boundsOf(anatomy.regions.filter((r) => r.zone !== "outside"));
  const bands = (["host", "standby"] as const)
    .map((z) => [z, boundsOf(anatomy.regions.filter((r) => r.zone === z))] as const)
    .filter((b): b is readonly ["host" | "standby", Box] => b[1] !== null);
  const path = anatomy.paths.find((p) => p.id === pathId) ?? null;
  const pts = path ? pathPoints(anatomy.regions, path.hops) : [];

  return (
    <svg
      viewBox={viewBox}
      aria-label={`${anatomy.name} management map`}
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
      {chassis && (
        <g className="zone-outline">
          <rect
            x={chassis.x0 + MARGIN - CHASSIS_PAD}
            y={chassis.y0 + MARGIN - CHASSIS_PAD}
            width={chassis.x1 - chassis.x0 + 2 * CHASSIS_PAD}
            height={chassis.y1 - chassis.y0 + 2 * CHASSIS_PAD}
            rx={1.6}
            fill="#0f1826"
            stroke="#2a3a52"
            strokeWidth={0.35}
          />
        </g>
      )}
      {bands.map(([zone, b]) => (
        <g key={zone} className="zone-outline">
          <rect
            x={b.x0 + MARGIN - BAND_PAD}
            y={b.y0 + MARGIN - BAND_PAD}
            width={b.x1 - b.x0 + 2 * BAND_PAD}
            height={b.y1 - b.y0 + 2 * BAND_PAD}
            rx={1.2}
            fill="#111a28"
            stroke="#34465e"
            strokeWidth={0.3}
            strokeDasharray="1 0.6"
          />
          <text
            x={b.x0 + MARGIN - BAND_PAD + 0.2}
            y={
              zone === "host"
                ? b.y1 + MARGIN + BAND_PAD + 1.7
                : b.y0 + MARGIN - BAND_PAD - 0.5
            }
            fill="#5a6b82"
            fontSize={1.2}
            letterSpacing={0.2}
          >
            {BAND_LABEL[zone]}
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
                y={ry(r) + (r.h < 7 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
      {path && pts.length > 1 && (
        <g className="mgmt-path" pointerEvents="none">
          <polyline
            points={pts.map(([x, y]) => `${x + MARGIN},${y + MARGIN}`).join(" ")}
            fill="none"
            stroke={PATH_COLOR[path.kind]}
            strokeWidth={0.55}
            strokeLinejoin="round"
            strokeLinecap="round"
            strokeDasharray={path.kind === "out-of-band" ? "1.6 0.9" : undefined}
          />
          {pts.map(([x, y], i) => (
            <circle
              key={i}
              cx={x + MARGIN}
              cy={y + MARGIN}
              r={i === pts.length - 1 ? 0.95 : 0.55}
              fill={PATH_COLOR[path.kind]}
            />
          ))}
        </g>
      )}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        LEFT — the company and the home network
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the laptop: host band over always-on band
      </text>
    </svg>
  );
}
