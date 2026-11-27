import type { PlatformAnatomy, PlatformRegion, RegionKind } from "../types";

// Data-driven platform renderer: draws whatever regions the backend sends, so
// a different map is data (anatomy.py), not code. The links are derived from
// region kinds: spokes from the control plane down to each engine block, the
// write paths into DD Boost, and Boost up through the storage units to the
// store.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

const KIND_STYLE: Record<RegionKind, { fill: string; stroke: string; text: string }> = {
  ghost: { fill: "#0d1420", stroke: "#4a5a72", text: "#6b7c94" },
  control: { fill: "#1c1f3f", stroke: "#5a4fc9", text: "#8f7fff" },
  access: { fill: "#241f33", stroke: "#4a4066", text: "#8a7ab5" },
  insight: { fill: "#12282e", stroke: "#2e5666", text: "#4fa0c9" },
  lifecycle: { fill: "#161c2a", stroke: "#2b3950", text: "#7c8da6" },
  orchestration: { fill: "#12233a", stroke: "#3d5a9e", text: "#4f7cff" },
  storageunit: { fill: "#16281a", stroke: "#3a6647", text: "#6ab585" },
  storage: { fill: "#122b2b", stroke: "#2e5c54", text: "#4fa08a" },
  lock: { fill: "#2b1a1a", stroke: "#6b3a3a", text: "#c97a6a" },
  boost: { fill: "#1a2630", stroke: "#35566b", text: "#6aa5c4" },
  asset: { fill: "#2b2412", stroke: "#6b5a2b", text: "#c9a94f" },
  thirdparty: { fill: "#2b1f2b", stroke: "#6b4a6b", text: "#c48ac4" },
  platform: { fill: "#1b1f27", stroke: "#3a4352", text: "#8793a6" },
};

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL: Record<RegionKind, string> = {
  ghost: "#2a2233",
  control: "#2e3370",
  access: "#3a3355",
  insight: "#1d4555",
  lifecycle: "#1f2a40",
  orchestration: "#1d3a66",
  storageunit: "#24452e",
  storage: "#1d4a45",
  lock: "#4a2a24",
  boost: "#25435a",
  asset: "#4a3d18",
  thirdparty: "#4a3049",
  platform: "#2b3340",
};

const ENGINE_TOP_KINDS: RegionKind[] = ["orchestration", "storage", "lock"];

export function PlatformView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera,
  regionLook,
}: {
  anatomy: PlatformAnatomy;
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
  const rx = (r: PlatformRegion) => r.x + MARGIN;
  const ry = (r: PlatformRegion) => r.y + MARGIN;
  const mid = (r: PlatformRegion) => rx(r) + r.w / 2;

  const isOn = (r: PlatformRegion) => active?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  const control = of("control")[0];
  const engineTops = of(...ENGINE_TOP_KINDS);
  const units = of("storageunit");
  const stores = of("storage");
  const boost = of("boost")[0];
  const assets = of("asset");
  const tools = of("thirdparty");
  const assetsLit = assets.some(isOn) && !!boost && isOn(boost);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: PlatformRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isGhost = r.kind === "ghost";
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
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          // The console that is never built is always drawn dashed.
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
      aria-label={`${anatomy.name} platform map`}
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

      {/* Spokes: the control plane reaches every block of both engines.
          A spoke is lit only when both of its ends are. */}
      {control &&
        engineTops.map((r) => {
          const lit = isOn(control) && isOn(r);
          return (
            <line
              key={`spoke-${r.id}`}
              x1={mid(r)}
              y1={ry(control) + control.h}
              x2={mid(r)}
              y2={ry(r)}
              stroke={lit ? "#8f7fff" : "#2b3950"}
              strokeWidth={lit ? 0.45 : 0.2}
            />
          );
        })}
      {/* Storage units sit on the store and are reached through DD Boost. */}
      {units.map((u) => {
        const lit = isOn(u);
        const store = stores[0];
        return (
          <g key={`unit-${u.id}`} stroke={lit ? "#6ab585" : "#2b3950"} strokeWidth={lit ? 0.45 : 0.2}>
            {store && (
              <line x1={mid(u)} y1={ry(u)} x2={mid(u)} y2={ry(store) + store.h} />
            )}
            {boost && (
              <line x1={mid(u)} y1={ry(u) + u.h} x2={mid(u)} y2={ry(boost)} />
            )}
          </g>
        );
      })}
      {/* Write paths: Dell's own agents, from the assets across to DD Boost... */}
      {boost && assets.length > 0 && (
        <polyline
          points={`${Math.max(...assets.map((a) => rx(a) + a.w))},${
            ry(assets[0]) + assets[0].h / 2
          } ${rx(boost) - 4},${ry(assets[0]) + assets[0].h / 2} ${rx(boost) - 4},${
            ry(boost) + boost.h / 2
          } ${rx(boost)},${ry(boost) + boost.h / 2}`}
          fill="none"
          stroke={assetsLit ? "#c9a94f" : "#2b3950"}
          strokeWidth={assetsLit ? 0.5 : 0.2}
          strokeDasharray="1 0.8"
        />
      )}
      {/* ...and a third-party tool, straight up into it. */}
      {boost &&
        tools.map((t) => {
          const lit = isOn(t) && isOn(boost);
          return (
            <line
              key={`tool-${t.id}`}
              x1={mid(t)}
              y1={ry(t)}
              x2={mid(t)}
              y2={ry(boost) + boost.h}
              stroke={lit ? "#c48ac4" : "#2b3950"}
              strokeWidth={lit ? 0.5 : 0.2}
              strokeDasharray="1 0.8"
            />
          );
        })}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        DECIDES ↑ — one control plane over both engines
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        WRITES ↓ — through DD Boost
      </text>
    </svg>
  );
}
