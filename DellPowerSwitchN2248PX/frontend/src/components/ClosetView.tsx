import type { OutletState, PortState, RegionKind, SwitchAnatomy, SwitchRegion } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { barLabel, barSegments, cages, describePorts, fmtW, supplyLive } from "../ports";

// Data-driven closet renderer: draws whatever regions the backend sends, so
// a different closet is data (anatomy.py), not code. Power runs down the
// page: the circuit feeds the supply bays, the supplies feed the PoE system,
// and the PoE system feeds the ports. Given a trace step, each of the 48
// port squares takes the look of its state, a bar inside the PoE block shows
// budget, reservation and demand against the ports' own sum, the circuit
// shows its volts, and each supply bay shows what it delivers.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["outlet", "supply", "dcin", "cooling", "poe", "ports", "uplink", "pd"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const POWERED = "#6ab585";
const DENIED = "#d9a441";
const SHED = "#e0705c";
const IDLE = "#8494aa";
const WIRE = "#2b3950";

// The look of one port square, and of the cable under it.
const PORT_LOOK: Record<PortState, { fill: string; fillOpacity: number; stroke: string; dash?: string }> = {
  empty: { fill: IDLE, fillOpacity: 0.18, stroke: "none" },
  off: { fill: "none", fillOpacity: 0, stroke: IDLE },
  powered: { fill: POWERED, fillOpacity: 0.95, stroke: "none" },
  denied: { fill: "none", fillOpacity: 0, stroke: DENIED, dash: "0.5 0.4" },
  shed: { fill: SHED, fillOpacity: 0.25, stroke: SHED },
};

export function ClosetView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  state,
  psuWatts,
  scaleW,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: SwitchAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step being shown. Without one (the anatomy and catalog pages)
  // every port is drawn neutral and no bar, volts or watts are shown.
  state?: OutletState | null;
  // What one supply delivers on each line, and the bar's scale (the ports'
  // own sum), both from the backend's arithmetic block.
  psuWatts?: { low: number; high: number };
  scaleW?: number;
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
  const rx = (r: SwitchRegion) => r.x + MARGIN;
  const ry = (r: SwitchRegion) => r.y + MARGIN;
  const mid = (r: SwitchRegion) => rx(r) + r.w / 2;
  const by = (id: string) => anatomy.regions.find((r) => r.id === id);

  const outlet = by("outlet");
  const poe = by("poe-system");
  const supplies = anatomy.regions.filter((r) => r.kind === "supply").sort((a, b) => a.x - b.x);
  const portBlocks = anatomy.regions.filter((r) => r.kind === "ports").sort((a, b) => a.x - b.x);
  const devices = anatomy.regions.filter((r) => r.kind === "pd").sort((a, b) => a.x - b.x);

  // Port squares per block: the left block starts at port 1, the right at 25.
  const cagesOf = (block: SwitchRegion, i: number) =>
    cages(rx(block), ry(block), block.w, block.h, 1 + 24 * i);
  const stateOf = (port: number): PortState | null => (state ? state.portStates[port - 1] ?? "empty" : null);
  const bayLive = (i: number) => (state ? supplyLive(i + 1, state.suppliesInstalled, state.switchOn) : false);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // What a region says on its second line for the step being shown.
  const note = (r: SwitchRegion): string | null => {
    if (!state) return null;
    if (r.kind === "outlet") return `${state.lineVoltage} V`;
    if (r.kind === "supply") {
      const i = supplies.indexOf(r);
      if (bayLive(i)) return psuWatts ? `gives ${fmtW(psuWatts[state.line])}` : "live";
      if (i < state.suppliesInstalled) return "cord not live";
      return state.phase === "supply-lost" ? "pulled" : "empty bay";
    }
    if (r.kind === "dcin") return "not used here";
    if (r.kind === "pd") {
      const i = devices.indexOf(r);
      const mine = state.portStates.slice(24 * i, 24 * i + 24);
      const plugged = mine.filter((s) => s !== "empty").length;
      const on = mine.filter((s) => s === "powered").length;
      return plugged ? `${on} of ${plugged} powered` : "none plugged in";
    }
    return null;
  };
  // An absent supply is drawn dim.
  const absent = (r: SwitchRegion) =>
    !!state && r.kind === "supply" && supplies.indexOf(r) >= state.suppliesInstalled;

  const renderRegion = (r: SwitchRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const fontSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && fontSize >= 0.95;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const second = note(r);
    const dim = absent(r) ? 0.45 : 1;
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
            ? { opacity: look.opacity * dim, transform: `translate(${look.dx}px, ${look.dy}px)` }
            : dim < 1
              ? { opacity: dim }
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
          strokeDasharray={absent(r) ? "0.9 0.7" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (second || r.kind === "ports" || r.kind === "poe" ? 3 : r.h / 2 + fontSize * 0.35)}
            textAnchor="middle"
            fill={isSel || isActive ? "var(--accent)" : style.text}
            fontSize={fontSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
        {second && (
          <text
            className="region-note"
            data-note={r.id}
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.kind === "outlet" ? 7 : 6.4)}
            textAnchor="middle"
            fill={style.text}
            fontSize={r.kind === "outlet" ? 3 : 1.55}
            fontWeight={r.kind === "outlet" ? 600 : 400}
          >
            {second}
          </text>
        )}
      </g>
    );
  };

  const bar = state && poe && scaleW
    ? barSegments(state.poeBudgetW, state.poeReservedW, state.poeDemandW, scaleW)
    : null;
  const barX = poe ? rx(poe) + 2 : 0;
  const barW = poe ? poe.w - 4 : 0;
  const barY = poe ? ry(poe) + 4.1 : 0;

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

      {/* Power runs down the page: circuit, supplies, PoE system, ports. */}
      <g fill="none">
        {outlet &&
          supplies.map((s, i) => {
            const live = bayLive(i);
            // Supply 1 sits beside the circuit; supply 2's cord runs under it.
            const d =
              i === 0
                ? `M ${rx(outlet) + outlet.w} ${ry(outlet) + outlet.h / 2} H ${rx(s)}`
                : `M ${rx(outlet) + outlet.w - 3} ${ry(outlet) + outlet.h} V ${ry(s) + s.h + 1.4} H ${mid(s) - 3} V ${ry(s) + s.h}`;
            return (
              <path
                key={`cord-${s.id}`}
                className={live ? "cord cord-live" : "cord"}
                d={d}
                stroke={live ? POWERED : WIRE}
                strokeWidth={live ? 0.4 : 0.25}
                strokeDasharray={state && !live ? "0.9 0.9" : undefined}
              />
            );
          })}
        {poe &&
          supplies.map((s, i) => {
            const live = bayLive(i);
            return (
              <line
                key={`rail-${s.id}`}
                x1={mid(s) + 2}
                y1={ry(s) + s.h}
                x2={mid(s) + 2}
                y2={ry(poe)}
                stroke={live ? POWERED : WIRE}
                strokeWidth={live ? 0.4 : 0.25}
                strokeDasharray={state && !live ? "0.9 0.9" : undefined}
              />
            );
          })}
        {poe &&
          portBlocks.map((b) => (
            <line
              key={`feed-${b.id}`}
              x1={mid(b)}
              y1={ry(poe) + poe.h}
              x2={mid(b)}
              y2={ry(b)}
              stroke={state?.switchOn ? POWERED : WIRE}
              strokeWidth={state?.switchOn ? 0.4 : 0.25}
            />
          ))}
        {/* One cable per plugged-in port, down to the device group below. */}
        {portBlocks.map((b, i) => {
          const dev = devices[i];
          if (!dev) return null;
          return cagesOf(b, i).map((c) => {
            const st = stateOf(c.port);
            if (st === "empty") return null;
            // Odd ports are the top row; only the bottom row's cable is
            // drawn from its own square, the top row's runs beside it.
            const x = c.x + c.w / 2 + (c.port % 2 ? -0.45 : 0.45);
            return (
              <line
                key={`cable-${c.port}`}
                x1={x}
                y1={ry(b) + b.h}
                x2={x}
                y2={ry(dev)}
                stroke={st === "powered" ? POWERED : st === "shed" ? SHED : st === "denied" ? DENIED : WIRE}
                strokeOpacity={st === "powered" || st === null ? 1 : 0.7}
                strokeWidth={st === "powered" ? 0.26 : 0.18}
                strokeDasharray={st === "denied" || st === "shed" ? "0.6 0.6" : undefined}
              />
            );
          });
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      {/* The faceplate: 24 squares in each half, one per port. */}
      {portBlocks.map((b, i) => {
        const look = regionLook?.(b.id);
        return (
          <g
            key={`${b.id}-ports`}
            className="port-squares"
            pointerEvents="none"
            aria-hidden
            style={
              look
                ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
                : undefined
            }
          >
            {cagesOf(b, i).map((c) => {
              const st = stateOf(c.port);
              const l = st ? PORT_LOOK[st] : { fill: KIND_STYLE.ports.stroke, fillOpacity: 0.55, stroke: "none" };
              return (
                <rect
                  key={c.port}
                  className={st ? `port port-${st}` : "port"}
                  data-port={c.port}
                  data-state={st ?? undefined}
                  x={c.x}
                  y={c.y}
                  width={c.w}
                  height={c.h}
                  rx={0.3}
                  fill={l.fill}
                  fillOpacity={l.fillOpacity}
                  stroke={l.stroke}
                  strokeWidth={l.stroke === "none" ? 0 : 0.25}
                  strokeDasharray={"dash" in l ? l.dash : undefined}
                />
              );
            })}
          </g>
        );
      })}

      {/* The budget bar, drawn against every port at full power. */}
      {state && poe && bar && (
        <g
          className="budget-bar"
          pointerEvents="none"
          role="img"
          aria-label={describePorts(state.portStates, state.poeBudgetW, state.poeReservedW, state.poeDemandW)}
          style={
            regionLook
              ? {
                  opacity: regionLook(poe.id).opacity,
                  transform: `translate(${regionLook(poe.id).dx}px, ${regionLook(poe.id).dy}px)`,
                }
              : undefined
          }
        >
          <rect x={barX} y={barY} width={barW} height={2.4} rx={0.4} fill="#0d1420" fillOpacity={0.55} stroke={IDLE} strokeWidth={0.15} />
          {bar.short && (
            <rect
              className="bar-demand"
              x={barX + bar.budget * barW}
              y={barY}
              width={(bar.demand - bar.budget) * barW}
              height={2.4}
              fill="none"
              stroke={DENIED}
              strokeWidth={0.25}
              strokeDasharray="0.6 0.5"
            />
          )}
          <rect className="bar-budget" x={barX} y={barY} width={bar.budget * barW} height={2.4} rx={0.4} fill={POWERED} fillOpacity={0.22} stroke={POWERED} strokeWidth={0.25} />
          <rect className="bar-reserved" x={barX} y={barY} width={bar.reserved * barW} height={2.4} rx={0.4} fill={POWERED} fillOpacity={0.95} />
          <text className="bar-label" x={barX} y={ry(poe) + 3} fill={KIND_STYLE.poe.text} fontSize={1.6} fontWeight={600}>
            {barLabel(state.switchOn, state.poeBudgetW, state.poeReservedW)}
          </text>
          <text className="bar-asked" x={barX + barW} y={ry(poe) + 3} textAnchor="end" fill={KIND_STYLE.poe.text} fontSize={1.6}>
            {state.devicesConnected > 0 ? `devices ask for ${fmtW(state.poeDemandW)}` : "no devices plugged in"}
          </text>
          <text x={barX} y={ry(poe) + 8.3} fill={KIND_STYLE.poe.text} fontSize={1.35}>
            0 W
          </text>
          <text x={barX + barW} y={ry(poe) + 8.3} textAnchor="end" fill={KIND_STYLE.poe.text} fontSize={1.35}>
            every port at full power: {fmtW(scaleW ?? 0)}
          </text>
        </g>
      )}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.6}>
        Each square is a port: filled is powered, dashed is denied, red is turned off on this step
      </text>
    </svg>
    </MapFrame>
  );
}
