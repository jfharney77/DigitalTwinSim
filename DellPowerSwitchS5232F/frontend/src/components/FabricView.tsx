import type { FabricAnatomy, FabricRegion, FabricState, RegionKind, SpineState } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { describeSpines, linkPoints, spineBadge, spineCages } from "../spines";

// Data-driven row renderer: draws whatever regions the backend sends, so a
// different row is data (anatomy.py), not code. Each spine is drawn with its
// 32 QSFP28 cages, each leaf pair with its two leaves, and one line per
// pair-to-spine bundle. Given a trace step, a cage is filled when a leaf link
// lands on it, a line is solid when its spine is forwarding, and each pair
// carries its leaf's ratio.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["spine", "leaf", "server"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const LINK_UP = "#4fa0c9";
const LINK_AWAY = "#d98b8b";
const LINK_IDLE = "#2b3950";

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
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step being shown. Without one (the anatomy and catalog
  // pages) every cage is drawn neutral, every link idle and no badge shown.
  state?: FabricState | null;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // map draws exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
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
  const box = (r: FabricRegion) => ({ x: rx(r), y: ry(r), w: r.w, h: r.h });

  const by = (kind: RegionKind) => anatomy.regions.filter((r) => r.kind === kind);
  const spines = by("spine");
  const pairs = by("leaf");
  const servers = by("server")[0];
  const topRowY = pairs.length > 0 ? Math.min(...pairs.map(ry)) : 0;

  const spineState = (i: number): SpineState => (state ? state.spineStates[i] ?? "absent" : "up");
  const pairsPresent = state ? state.leafPairs : pairs.length;
  const cabled = !!state && state.step >= 1;
  const routed = !!state && state.linksUp > 0;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const lookStyle = (id: string, extra = 1) => {
    const look = regionLook?.(id);
    if (look) {
      return {
        opacity: look.opacity * extra,
        transform: `translate(${look.dx}px, ${look.dy}px)`,
      };
    }
    return extra < 1 ? { opacity: extra } : undefined;
  };

  // A region that is not there yet (an empty spine position, a pair still to
  // come) is drawn faint and dashed.
  const missing = (r: FabricRegion): boolean => {
    if (!state) return false;
    if (r.kind === "spine") return spineState(spines.indexOf(r)) === "absent";
    if (r.kind === "leaf") return pairs.indexOf(r) >= pairsPresent;
    return false;
  };

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const len = r.label.length || 1;
    const fontSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && fontSize >= 0.95;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const gone = missing(r);
    const away =
      r.kind === "spine" && !!state && ["reloading", "failed", "dark"].includes(spineState(spines.indexOf(r)));
    const labelY = r.kind === "server" ? ry(r) + r.h / 2 + fontSize * 0.35 : ry(r) + 2.5;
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
        style={lookStyle(r.id, gone ? 0.4 : 1)}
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
          strokeDasharray={gone || away ? "1 0.8" : undefined}
        />
        {showLabel && (
          <text
            x={r.kind === "server" ? rx(r) + 1.5 : rx(r) + r.w / 2}
            y={labelY}
            textAnchor={r.kind === "server" ? "start" : "middle"}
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

  const textFill = (r: FabricRegion) =>
    active?.has(r.id) || r.id === selected ? "var(--accent)" : KIND_STYLE[r.kind].text;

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

      {/* One line per pair-to-spine bundle, and one from each pair down to
          the server ports. Drawn under the regions. */}
      <g fill="none" className="row-links">
        {pairs.map((p, pi) => {
          const here = pi < pairsPresent;
          return spines.map((s, si) => {
            const st = spineState(si);
            if (state && (st === "absent" || !here || !cabled)) return null;
            const up = state ? st === "up" && routed : false;
            const awayNow = !!state && (st === "reloading" || st === "failed");
            return (
              <polyline
                key={`${p.id}-${s.id}`}
                className={up ? "row-link row-link-up" : awayNow ? "row-link row-link-away" : "row-link"}
                points={linkPoints(box(p), box(s), pi, pairs.length, topRowY, si, spines.length)}
                stroke={up ? LINK_UP : awayNow ? LINK_AWAY : LINK_IDLE}
                strokeWidth={up ? 0.22 : 0.16}
                strokeDasharray={awayNow ? "0.7 0.7" : undefined}
                opacity={state ? (up ? 0.8 : 0.7) : 0.6}
                style={lookStyle(s.id)}
              />
            );
          });
        })}
        {servers && pairs.filter((p) => ry(p) + p.h > topRowY + p.h + 0.01).map((p, i) => {
          const pi = pairs.indexOf(p);
          const here = pi < pairsPresent;
          return (
            <line
              key={`${p.id}-down`}
              x1={rx(p) + p.w / 2}
              y1={ry(p) + p.h}
              x2={rx(p) + p.w / 2}
              y2={ry(servers)}
              stroke={state && here && routed ? "#6ab585" : LINK_IDLE}
              strokeWidth={0.3}
              opacity={!state || here ? 1 : 0.4}
              data-i={i}
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      {/* Each spine: 32 QSFP28 cages and a line saying what it is doing. */}
      {spines.map((s, si) => {
        const st = spineState(si);
        const used = state ? (st === "absent" || !cabled ? 0 : state.spinePortsUsed) : 0;
        const badge = state ? spineBadge(st, state.spinePortsUsed) : null;
        const bad = st === "reloading" || st === "failed";
        return (
          <g
            key={`${s.id}-cages`}
            className="spine-cages"
            pointerEvents="none"
            style={lookStyle(s.id, st === "absent" ? 0.4 : 1)}
          >
            {spineCages(rx(s), ry(s), s.w, s.h).map((c) => {
              const filled = c.index < used;
              return (
                <rect
                  key={c.index}
                  className={filled ? "cage cage-used" : "cage cage-free"}
                  x={c.x} y={c.y} width={c.w} height={c.h} rx={0.15}
                  fill={filled ? (bad ? LINK_AWAY : LINK_UP) : "#8494aa"}
                  fillOpacity={filled ? (st === "up" ? 0.95 : 0.6) : 0.3}
                />
              );
            })}
            {badge && (
              <text
                className={bad ? "spine-badge spine-badge-away" : "spine-badge"}
                data-state={st}
                x={rx(s) + s.w / 2}
                y={ry(s) + 5.6}
                textAnchor="middle"
                fill={textFill(s)}
                fontSize={1.5}
                fontWeight={bad ? 700 : 600}
              >
                {badge}
              </text>
            )}
          </g>
        );
      })}

      {/* Each pair: its two leaves, and one leaf's ratio. */}
      {pairs.map((p, pi) => {
        const here = pi < pairsPresent;
        const lw = (p.w - 2.4) / 2;
        return (
          <g
            key={`${p.id}-leaves`}
            className="pair-leaves"
            pointerEvents="none"
            style={lookStyle(p.id, !state || here ? 1 : 0.4)}
          >
            {[0, 1].map((k) => (
              <rect
                key={k}
                x={rx(p) + 0.9 + k * (lw + 0.6)}
                y={ry(p) + 3.4}
                width={lw}
                height={1.5}
                rx={0.2}
                fill={state && here && routed ? LINK_UP : "#8494aa"}
                fillOpacity={state && here && routed ? 0.9 : 0.35}
              />
            ))}
            {state && here && routed && (
              <text
                className="pair-ratio"
                x={rx(p) + p.w / 2}
                y={ry(p) + p.h - 1.2}
                textAnchor="middle"
                fill={textFill(p)}
                fontSize={1.5}
                fontWeight={600}
              >
                {state.leafRatio}
              </text>
            )}
          </g>
        );
      })}

      {state && servers && (
        <text
          className="server-count"
          pointerEvents="none"
          x={rx(servers) + servers.w - 1.5}
          y={ry(servers) + servers.h / 2 + 0.6}
          textAnchor="end"
          fill={textFill(servers)}
          fontSize={1.6}
          fontWeight={600}
          style={lookStyle(servers.id)}
        >
          {state.serverPorts.toLocaleString("en-US")} ports on {state.leaves} leaves
          {state.serverPortsCutOff === 0 ? " · 0 cut off" : ` · ${state.serverPortsCutOff} cut off`}
        </text>
      )}

      {state && (
        <desc>{describeSpines(state.spineStates, state.spinePortsUsed)}</desc>
      )}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.6}>
        One line is all the links between one leaf pair and one spine
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.6}>
        The spine's two 10 GbE ports are not drawn
      </text>
    </svg>
    </MapFrame>
  );
}
