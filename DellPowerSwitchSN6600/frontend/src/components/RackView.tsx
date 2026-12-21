import { useId } from "react";
import type { RackAnatomy, RackRegion, RegionKind } from "../types";
import {
  DRY_COLOUR,
  RETURN_COLOUR,
  RISE_SCALE_K,
  SUPPLY_COLOUR,
  branchFill,
  branchRises,
  branchesFull,
  manifoldFill,
  riseColour,
  riseLabel,
  riseTick,
} from "../coolantPaint";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven rack renderer: draws whatever regions the backend sends, so a
// taller rack is data (anatomy.py), not code. The coolant path is derived
// from region kinds: CDU to the supply manifold, a branch through every
// switch, the return manifold back to the CDU, and inside the opened switch
// the plate circuit out to the coupler pair. Cold is drawn blue, warm red,
// and both stay grey until the trace lights the manifolds.
//
// With the optional `coolant` prop (DCI-381) the warm side is graded by the
// step's own coolant rise, a fill front is drawn while the fill step dwells,
// and a rise scale stands beside the return manifold. Without it the map is
// drawn exactly as before.

// What the trace step says about the coolant, for the graded drawing.
export interface CoolantPaint {
  phase: string;
  // The rack's rise, return minus supply (the trace's coolantRiseC).
  riseC: number;
  // One rise per switch, top to bottom, on the step that carries them.
  branchRiseC?: number[];
  liquidWatts: number;
  flowLpm: number;
  // Switches whose branch holds liquid (the trace's switchesFlooded). The
  // seated, dry loop lights its manifolds too, so this, not the lit set,
  // says whether there is coolant to colour.
  flooded: number;
  // 0..1 within the current state while playback dwells on it; 1 otherwise.
  dwellProgress: number;
}

const SCALE_H = 24; // the rise bar's height, in the anatomy's own units

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["power", "management", "manifold", "switch", "cdu", "facility", "optics", "asic", "cpu", "coldplate", "coupling"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function RackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  stopped,
  coolant,
}: {
  // The step's coolant figures. Absent: flat cold and warm, as before.
  coolant?: CoolantPaint;
  // The pumps are stopped: the coolant lines are drawn standing (dashed,
  // warm on both sides) instead of flowing.
  stopped?: boolean;
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
  anatomy: RackAnatomy;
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
  const rx = (r: RackRegion) => r.x + MARGIN;
  const ry = (r: RackRegion) => r.y + MARGIN;
  const mid = (r: RackRegion) => rx(r) + r.w / 2;

  const byX = (a: RackRegion, b: RackRegion) => a.x - b.x;
  const manifolds = anatomy.regions.filter((r) => r.kind === "manifold").sort(byX);
  const supply = manifolds[0];
  const ret = manifolds[manifolds.length - 1];
  const switches = anatomy.regions.filter((r) => r.kind === "switch");
  const cdu = anatomy.regions.find((r) => r.kind === "cdu");
  const facility = anatomy.regions.find((r) => r.kind === "facility");
  const plate = anatomy.regions.find((r) => r.kind === "coldplate");
  const coupling = anatomy.regions.find((r) => r.kind === "coupling");
  const power = anatomy.regions.find((r) => r.kind === "power");
  // Coolant is drawn moving once the trace lights the manifolds; the busbar
  // feeds are drawn live once the trace lights the busbar.
  const wet = manifolds.some((m) => active?.has(m.id));
  const live = !!power && (active?.has(power.id) ?? false);
  const COLD = stopped ? "#c97a6a" : wet ? "#4f7cff" : "#2b3950";
  const WARM = stopped || wet ? "#c97a6a" : "#2b3950";

  // The graded drawing. Standing coolant (pumps stopped) keeps its own look.
  const gradId = useId();
  const paint = coolant && !stopped && supply && ret ? coolant : null;
  const liquid = paint ? paint.flooded > 0 : wet;
  const n = switches.length;
  const filling = !!paint && paint.phase === "fill" && paint.dwellProgress < 1;
  const progress = paint?.dwellProgress ?? 1;
  const rises = paint ? branchRises(paint.riseC, paint.branchRiseC, n) : [];
  // The front enters at the foot of the supply manifold (the CDU is below
  // it), so the lowest switch is the first branch it walks into.
  const order = (i: number) => n - 1 - i;
  const coldAt = (i: number) =>
    !paint
      ? COLD
      : filling
        ? branchFill(order(i), progress, n) > 0
          ? SUPPLY_COLOUR
          : DRY_COLOUR
        : liquid
          ? SUPPLY_COLOUR
          : DRY_COLOUR;
  const feed = !paint ? COLD : liquid ? SUPPLY_COLOUR : DRY_COLOUR;
  const warmAt = (i: number) =>
    !paint
      ? WARM
      : filling
        ? branchFill(order(i), progress, n) >= 1
          ? SUPPLY_COLOUR
          : DRY_COLOUR
        : liquid
          ? riseColour(rises[i])
          : DRY_COLOUR;
  // Everything downstream of the return manifold carries the mixed rise.
  const warmRack = !paint ? WARM : filling || !liquid ? DRY_COLOUR : riseColour(paint.riseC);
  const stripY = (sw: RackRegion) => ry(sw) + sw.h - 0.8;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: RackRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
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
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} rack map`}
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

      {/* The coolant path, derived from region kinds. */}
      <g
        strokeWidth={0.5}
        fill="none"
        strokeLinecap="round"
        strokeDasharray={stopped ? "0.6 1.4" : undefined}
        data-coolant={stopped ? "standing" : undefined}
      >
        {supply &&
          ret &&
          switches.map((sw, i) => (
            <g key={`${sw.id}-branch`}>
              <line
                x1={rx(supply) + supply.w}
                y1={ry(sw) + sw.h / 2}
                x2={rx(sw)}
                y2={ry(sw) + sw.h / 2}
                stroke={coldAt(i)}
              />
              <line
                x1={rx(sw) + sw.w}
                y1={ry(sw) + sw.h / 2}
                x2={rx(ret)}
                y2={ry(sw) + sw.h / 2}
                stroke={warmAt(i)}
              />
            </g>
          ))}
        {cdu && supply && (
          <line
            x1={mid(supply)}
            y1={ry(supply) + supply.h}
            x2={mid(supply)}
            y2={ry(cdu)}
            stroke={feed}
          />
        )}
        {facility && ret && (
          <line
            x1={mid(ret)}
            y1={ry(ret) + ret.h}
            x2={mid(ret)}
            y2={ry(facility)}
            stroke={warmRack}
          />
        )}
        {cdu && facility && (
          <line
            x1={rx(cdu) + cdu.w}
            y1={ry(cdu) + cdu.h / 2}
            x2={rx(facility)}
            y2={ry(facility) + facility.h / 2}
            stroke={warmRack}
          />
        )}
        {plate && coupling && (
          <line
            x1={rx(plate) + plate.w}
            y1={ry(plate) + plate.h / 2}
            x2={rx(coupling)}
            y2={ry(plate) + plate.h / 2}
            stroke={warmRack}
          />
        )}
      </g>
      {/* Busbar drops: one feed per switch, drawn dashed down the left of
          the switch stack and solid once the bar is live. */}
      {power && switches.length > 0 && (
        <line
          x1={rx(switches[0]) + 1.2}
          y1={ry(power) + power.h}
          x2={rx(switches[0]) + 1.2}
          y2={ry(switches[switches.length - 1])}
          stroke={live ? "#c9a94f" : "#3a3320"}
          strokeWidth={0.35}
          strokeDasharray={live ? undefined : "0.8 0.8"}
        />
      )}

      {anatomy.regions.map(renderRegion)}

      {/* DCI-381: the coolant inside the manifolds and across each switch,
          graded by the step's rise, and the rise scale. Drawn over the
          regions and transparent to the pointer, so the map's regions keep
          their own structure. */}
      {paint && supply && ret && (() => {
        const sx = rx(supply) + supply.w - 0.7;
        const rxm = rx(ret) + 0.7;
        const foot = (m: RackRegion) => ry(m) + m.h - 0.6;
        const head = (m: RackRegion) => ry(m) + 0.6;
        const climbed = manifoldFill(progress);
        const full = branchesFull(progress, n);
        // The return manifold is wet up to the highest branch that has
        // delivered liquid into it.
        const lastFull = full > 0 ? switches[n - full] : null;
        const barX = rx(ret) + ret.w + 1.6;
        const barY = ry(ret) + (ret.h - SCALE_H) / 2;
        const tickY = barY + SCALE_H - riseTick(paint.riseC, RISE_SCALE_K, SCALE_H);
        const label = riseLabel(paint.riseC, paint.liquidWatts, paint.flowLpm);
        const flooded = filling ? full : paint.flooded;
        return (
          <g
            role="img"
            aria-label={`Coolant: ${label}. ${flooded} of ${n} switch branches flooded. Return lines are coloured by the rise on a 0 to ${RISE_SCALE_K} K scale.`}
            data-coolant-paint={filling ? "filling" : liquid ? "wet" : "dry"}
            data-rise={paint.riseC.toFixed(1)}
            pointerEvents="none"
          >
            <defs>
              {switches.map((sw, i) => (
                <linearGradient
                  key={sw.id}
                  id={`${gradId}-${i}`}
                  gradientUnits="userSpaceOnUse"
                  x1={rx(sw)}
                  y1={0}
                  x2={rx(sw) + sw.w}
                  y2={0}
                >
                  <stop offset="0" stopColor={SUPPLY_COLOUR} />
                  <stop offset="1" stopColor={riseColour(rises[i])} data-return-end={sw.id} />
                </linearGradient>
              ))}
              <linearGradient id={`${gradId}-scale`} x1="0" y1="1" x2="0" y2="0">
                <stop offset="0" stopColor={SUPPLY_COLOUR} />
                <stop offset="1" stopColor={RETURN_COLOUR} />
              </linearGradient>
            </defs>

            <g strokeWidth={0.5} strokeLinecap="round" fill="none">
              <line
                x1={sx}
                y1={foot(supply)}
                x2={sx}
                y2={head(supply)}
                stroke={filling || !liquid ? DRY_COLOUR : SUPPLY_COLOUR}
              />
              {filling && climbed > 0 && (
                <line
                  data-fill-front="manifold"
                  x1={sx}
                  y1={foot(supply)}
                  x2={sx}
                  y2={foot(supply) - climbed * (foot(supply) - head(supply))}
                  stroke={SUPPLY_COLOUR}
                />
              )}
              <line
                x1={rxm}
                y1={foot(ret)}
                x2={rxm}
                y2={head(ret)}
                stroke={filling || !liquid ? DRY_COLOUR : riseColour(paint.riseC)}
              />
              {filling && lastFull && (
                <line
                  x1={rxm}
                  y1={foot(ret)}
                  x2={rxm}
                  y2={ry(lastFull) + lastFull.h / 2}
                  stroke={SUPPLY_COLOUR}
                />
              )}
            </g>

            {switches.map((sw, i) => {
              const f = filling ? branchFill(order(i), progress, n) : 1;
              return (
                <g key={`${sw.id}-strip`}>
                  <rect
                    x={rx(sw)}
                    y={stripY(sw)}
                    width={sw.w}
                    height={0.45}
                    fill={filling || !liquid ? DRY_COLOUR : `url(#${gradId}-${i})`}
                  />
                  {filling && f > 0 && (
                    <rect
                      data-fill-front={sw.id}
                      x={rx(sw)}
                      y={stripY(sw)}
                      width={sw.w * f}
                      height={0.45}
                      fill={SUPPLY_COLOUR}
                    />
                  )}
                </g>
              );
            })}

            <g data-rise-scale>
              <rect
                x={barX}
                y={barY}
                width={0.9}
                height={SCALE_H}
                fill={`url(#${gradId}-scale)`}
              />
              <line
                data-rise-tick
                x1={barX - 0.7}
                y1={tickY}
                x2={barX + 1.6}
                y2={tickY}
                stroke="#e8eef7"
                strokeWidth={0.35}
              />
              <text x={barX + 0.45} y={barY - 0.9} textAnchor="middle" fill="#8494aa" fontSize={1.4}>
                {RISE_SCALE_K} K
              </text>
              <text x={barX + 0.45} y={barY + SCALE_H + 1.9} textAnchor="middle" fill="#8494aa" fontSize={1.4}>
                0
              </text>
              <text
                x={barX + 3.6}
                y={barY + SCALE_H / 2}
                textAnchor="middle"
                fill="#c7d2e0"
                fontSize={1.5}
                transform={`rotate(-90 ${barX + 3.6} ${barY + SCALE_H / 2})`}
              >
                {label}
              </text>
            </g>
          </g>
        );
      })()}

      {overlay}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        {stopped
          ? "PUMPS STOPPED: coolant standing, no fans"
          : "RACK ↑ — cold in on the left, warm out on the right, no fans"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        ONE SWITCH, OPENED ↓
      </text>
    </svg>
    </MapFrame>
  );
}
