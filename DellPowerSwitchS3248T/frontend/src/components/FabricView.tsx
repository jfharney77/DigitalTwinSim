import type { FabricAnatomy, FabricRegion, FabricState, RackRow, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { describeFaceplate, endpointLook, faceplate, portBadge, rackLayout } from "../ports";
import type { EndpointLook } from "../ports";

// Data-driven row renderer: draws whatever regions the backend sends, so a
// different row is data (anatomy.py), not code. The switch is drawn with its
// 48 RJ45, 4 SFP+ and 2 QSFP28 cages, and each rack with one square per
// management endpoint. Given a trace step, each copper cage takes the colour
// of its state (linked, free, failed), each endpoint square shows whether it
// is linked and reachable, and a badge under the switch's name counts the
// ports. The data fabric is joined to nothing.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["core", "uplink", "switch", "power", "rack", "fabric"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The rows a rack shows when no trace says otherwise (the default build).
const DEFAULT_ROWS: RackRow[] = [
  { id: "idrac", label: "iDRAC", count: 8 },
  { id: "leaf", label: "fabric switch", count: 2 },
  { id: "pdu", label: "PDU", count: 2 },
  { id: "ctrl", label: "controller", count: 1 },
];

const LOOK_FILL: Record<EndpointLook, string> = {
  dark: "#3a4658",
  linked: "#c9a94f",
  reachable: "#6ab585",
  down: "#d98b8b",
  elsewhere: "#3a4658",
};

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  state,
  rackRows,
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
  // pages) every cage and square is drawn neutral and no badge is shown.
  state?: FabricState | null;
  // The kinds of endpoint in a rack, from the trace's arithmetic block.
  rackRows?: RackRow[];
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
  const mid = (r: FabricRegion) => rx(r) + r.w / 2;

  const by = (kind: RegionKind) => anatomy.regions.filter((r) => r.kind === kind);
  const sw = by("switch")[0];
  const core = by("core")[0];
  const up = by("uplink")[0];
  const fabric = by("fabric")[0];
  const racks = by("rack");
  const psus = by("power");
  const rows = rackRows ?? DEFAULT_ROWS;
  const racksManaged = state ? state.racks : racks.length;
  const reachable = !!state && state.endpointsReachable > 0;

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

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const len = r.label.length || 1;
    const fontSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && fontSize >= 0.95;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const rackIndex = racks.indexOf(r);
    const elsewhere = r.kind === "rack" && rackIndex >= racksManaged;
    const psuOff =
      r.kind === "power" && !!state && psus.indexOf(r) >= 0 && !supplyOn(state, psus.indexOf(r));
    // Tall blocks carry their name at the top; short ones centre it.
    const labelY =
      r.kind === "switch" || r.kind === "rack" || r.kind === "fabric"
        ? ry(r) + 2.7
        : ry(r) + r.h / 2 + fontSize * 0.35;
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
        style={lookStyle(r.id, elsewhere ? 0.4 : 1)}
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
          strokeDasharray={
            (r.kind === "fabric" && state?.fabricDown) || psuOff ? "1 0.8" : undefined
          }
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={labelY}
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

  const cages = sw ? faceplate(rx(sw), ry(sw), sw.w, sw.h) : [];
  const badge = state
    ? portBadge(state.switchUp, state.portsUsed, state.portsFailed, state.portsFree)
    : null;
  const uplinkLit = !!state && state.uplinksUp > 0;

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

      {/* The management path: core, uplinks, switch, one bundle per rack.
          Nothing is drawn to the data fabric. */}
      <g fill="none">
        {sw && up && core && [-1, 1].map((side) => (
          <line
            key={`up${side}`}
            className={uplinkLit ? "oob-link oob-link-up" : "oob-link"}
            x1={mid(up) + side * 3}
            y1={ry(sw)}
            x2={mid(up) + side * 3}
            y2={ry(core) + core.h}
            stroke={uplinkLit ? "#5a4fc9" : "#2b3950"}
            strokeWidth={uplinkLit ? 0.45 : 0.3}
          />
        ))}
        {sw && racks.map((r, i) => {
          const linked = state ? (state.rackEndpointsLinked[i] ?? 0) > 0 : false;
          const here = i < racksManaged;
          return (
            <line
              key={`bundle-${r.id}`}
              x1={mid(r)}
              y1={ry(r)}
              x2={mid(r) * 0.6 + mid(sw) * 0.4}
              y2={ry(sw) + sw.h}
              stroke={linked ? (reachable ? "#6ab585" : "#c9a94f") : "#2b3950"}
              strokeWidth={linked ? 0.5 : 0.3}
              strokeDasharray={here ? undefined : "0.9 0.9"}
              opacity={here ? 1 : 0.4}
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      {/* The faceplate: 48 RJ45, 4 SFP+ and 2 QSFP28 cages. */}
      {sw && (
        <g
          className="faceplate"
          pointerEvents="none"
          role={state ? "img" : undefined}
          aria-hidden={state ? undefined : true}
          aria-label={state && badge ? `${describeFaceplate(state.portStates)} ${badge}.` : undefined}
          style={lookStyle(sw.id)}
        >
          {cages.map((c) => {
            if (c.kind === "rj45") {
              const s = state ? state.portStates[c.index] : "free";
              const fill = s === "linked" ? "#c9a94f" : s === "failed" ? "#d98b8b" : "#8494aa";
              return (
                <rect
                  key={`r${c.index}`}
                  className={`cage cage-rj45 cage-${s}`}
                  data-state={state ? s : undefined}
                  x={c.x} y={c.y} width={c.w} height={c.h} rx={0.15}
                  fill={fill}
                  fillOpacity={s === "linked" || s === "failed" ? 0.95 : s === "off" ? 0.18 : 0.35}
                />
              );
            }
            if (c.kind === "sfp") {
              return (
                <rect
                  key={`s${c.index}`}
                  className="cage cage-sfp"
                  x={c.x} y={c.y} width={c.w} height={c.h} rx={0.15}
                  fill="#4fa0c9"
                  fillOpacity={state && !state.switchUp ? 0.18 : 0.35}
                />
              );
            }
            const on = state ? c.index < state.uplinksUp : true;
            return (
              <rect
                key={`q${c.index}`}
                className={on ? "cage cage-qsfp cage-up" : "cage cage-qsfp"}
                x={c.x} y={c.y} width={c.w} height={c.h} rx={0.25}
                fill="#5a4fc9"
                fillOpacity={on ? 0.9 : 0.25}
              />
            );
          })}
          {badge && (
            <text
              className="port-badge"
              x={rx(sw) + sw.w / 2}
              y={ry(sw) + 5.9}
              textAnchor="middle"
              fill={KIND_STYLE.switch.text}
              fontSize={1.85}
              fontWeight={600}
            >
              {badge}
            </text>
          )}
        </g>
      )}

      {/* Each rack: one square per management endpoint. */}
      {racks.map((r, i) => {
        const lay = rackLayout(r.id, rows, rx(r), ry(r), r.w, r.h);
        const linkedHere = state ? state.rackEndpointsLinked[i] ?? 0 : 0;
        const here = i < racksManaged;
        const status = !state
          ? null
          : !here
            ? "on another switch"
            : linkedHere === 0
              ? "not linked"
              : `${linkedHere} of ${state.endpointsPerRack} linked`;
        return (
          <g
            key={`${r.id}-endpoints`}
            className="rack-endpoints"
            pointerEvents="none"
            role={state ? "img" : undefined}
            aria-hidden={state ? undefined : true}
            aria-label={state ? `${r.label}: ${status}.` : undefined}
            style={lookStyle(r.id, here ? 1 : 0.4)}
          >
            {lay.labels.map((l) => (
              <text key={l.text} x={l.x} y={l.y} fill={KIND_STYLE.rack.text} fontSize={lay.fontSize}>
                {l.text}
              </text>
            ))}
            {lay.squares.map((s) => {
              const look: EndpointLook = state
                ? endpointLook(i, racksManaged, linkedHere, reachable, state.endpointDown === s.id)
                : "dark";
              return (
                <rect
                  key={s.id}
                  className={`endpoint endpoint-${look}`}
                  x={s.x} y={s.y} width={s.size} height={s.size} rx={0.2}
                  fill={state ? LOOK_FILL[look] : "#8494aa"}
                  fillOpacity={state ? (look === "dark" || look === "elsewhere" ? 0.6 : 0.95) : 0.45}
                />
              );
            })}
            {status && (
              <text
                className="rack-status"
                x={rx(r) + r.w - 1.2}
                y={ry(r) + r.h - 1.1}
                textAnchor="end"
                fill={KIND_STYLE.rack.text}
                fontSize={1.3}
              >
                {status}
              </text>
            )}
          </g>
        );
      })}

      {/* Supply and data-fabric status lines. */}
      {state && psus.map((p, i) => (
        <text
          key={`${p.id}-status`}
          className="psu-status"
          pointerEvents="none"
          x={rx(p) + p.w / 2}
          y={ry(p) + p.h / 2 + 3.2}
          textAnchor="middle"
          fill={KIND_STYLE.power.text}
          fontSize={1.3}
          style={lookStyle(p.id)}
        >
          {supplyOn(state, i) ? `${state.supplyLoadPct.toFixed(1)}%` : "off"}
        </text>
      ))}
      {state && fabric && (
        <text
          className={state.fabricDown ? "fabric-status fabric-status-down" : "fabric-status"}
          pointerEvents="none"
          x={rx(fabric) + fabric.w / 2}
          y={ry(fabric) + 5.5}
          textAnchor="middle"
          fill={active?.has(fabric.id) ? "var(--accent)" : KIND_STYLE.fabric.text}
          fontSize={1.35}
          fontWeight={state.fabricDown ? 700 : 400}
          style={lookStyle(fabric.id)}
        >
          {state.fabricDown ? "down in rack 2" : "forwarding"}
        </text>
      )}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.6}>
        The two 100 GbE cages are on the rear of the real switch
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.6}>
        One cable from each endpoint; none to the data fabric
      </text>
    </svg>
    </MapFrame>
  );
}

// Which supply bay is delivering power. With one supply on, it is PSU 1
// until the supply-pull step, where PSU 1 is the one pulled.
function supplyOn(state: FabricState, index: number): boolean {
  if (state.suppliesOn >= 2) return true;
  if (state.suppliesOn === 0) return false;
  return state.phase === "supply-pull" ? index === 1 : index === 0;
}
