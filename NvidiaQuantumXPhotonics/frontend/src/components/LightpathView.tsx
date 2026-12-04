import type { SwitchAnatomy, SwitchRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven renderer: draws whatever regions the backend sends, so the map
// is data (anatomy.py), not code. The links are derived from region kinds:
// short copper stubs from the ASIC to each optical sub-assembly, data fibre
// from the sub-assemblies to the connectors and on to the far end, laser
// fibre from the laser sources back to the sub-assemblies, and — dashed, and
// only when the trace lights them — the board trace and cages a pluggable
// switch would have.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["cooling", "power", "asic", "engine", "fiber", "ghost", "faceplate", "laser", "farend", "package"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function LightpathView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  overlay,
  captions,
}: {
  anatomy: SwitchAnatomy;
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
  // Drawn over the regions, inside the map's margin (the compare view's outlines).
  overlay?: React.ReactNode;
  // The two orientation captions under the map. The compare view passes the
  // counterfactual's; without them the map prints its own, as before.
  captions?: string[];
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

  const byKind = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const asic = byKind("asic")[0];
  const engines = byKind("engine");
  const fibers = byKind("fiber");
  const faceplate = byKind("faceplate")[0];
  const laser = byKind("laser")[0];
  const farEnd = byKind("farend")[0];
  // The data fibre is the one level with the connectors; the laser fibre is
  // the one level with the laser sources.
  const overlapsY = (a: SwitchRegion, b?: SwitchRegion) =>
    !!b && a.y < b.y + b.h && b.y < a.y + a.h;
  const dataFiber = fibers.find((f) => overlapsY(f, faceplate));
  const laserFiber = fibers.find((f) => overlapsY(f, laser));
  const lit = (r?: SwitchRegion) => !!r && (active?.has(r.id) ?? false);
  const midY = (r: SwitchRegion) => ry(r) + r.h / 2;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: SwitchRegion) => {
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
          // What is never built is always drawn dashed.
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
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} light-path map`}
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

      {/* Copper: the ASIC to each optical sub-assembly. Millimetres. */}
      {asic && (
        <g stroke={lit(asic) ? "#8f7fff" : "#4a4066"} strokeWidth={0.5}>
          {engines.map((e) => {
            const above = e.y < asic.y;
            return (
              <line
                key={`cu-${e.id}`}
                x1={mid(e)}
                y1={above ? ry(e) + e.h : ry(e)}
                x2={mid(e)}
                y2={above ? ry(asic) : ry(asic) + asic.h}
              />
            );
          })}
        </g>
      )}
      {/* Data fibre: sub-assemblies to the fibre run, the run to the
          connectors, the connectors to the far end. */}
      {dataFiber && (
        <g
          stroke={lit(dataFiber) ? "#6ab585" : "#2b3950"}
          strokeWidth={0.22}
          fill="none"
        >
          {engines.map((e) => (
            <polyline
              key={`df-${e.id}`}
              points={`${rx(e) + e.w},${midY(e)} ${rx(dataFiber) - 2.5},${midY(e)} ${
                rx(dataFiber) - 2.5
              },${midY(dataFiber)} ${rx(dataFiber)},${midY(dataFiber)}`}
            />
          ))}
          {faceplate && (
            <line
              x1={rx(dataFiber) + dataFiber.w}
              y1={midY(dataFiber)}
              x2={rx(faceplate)}
              y2={midY(dataFiber)}
            />
          )}
          {faceplate && farEnd && (
            <line
              x1={rx(faceplate) + faceplate.w}
              y1={midY(faceplate)}
              x2={rx(farEnd)}
              y2={midY(faceplate)}
            />
          )}
        </g>
      )}
      {/* Laser fibre: the laser sources back to the sub-assemblies. */}
      {laserFiber && laser && (
        <g
          stroke={lit(laserFiber) ? "#c9a94f" : "#3a3320"}
          strokeWidth={0.22}
          strokeDasharray="0.5 0.5"
          fill="none"
        >
          <line
            x1={rx(laser)}
            y1={midY(laserFiber)}
            x2={rx(laserFiber) + laserFiber.w}
            y2={midY(laserFiber)}
          />
          {engines.map((e) => (
            <polyline
              key={`lf-${e.id}`}
              points={`${rx(laserFiber)},${midY(laserFiber)} ${rx(laserFiber) - 4},${midY(
                laserFiber,
              )} ${rx(laserFiber) - 4},${midY(e) + 1.2} ${rx(e) + e.w},${midY(e) + 1.2}`}
            />
          ))}
        </g>
      )}

      {anatomy.regions.map(renderRegion)}

      {overlay}
      <text x={MARGIN} y={H + 2.6} fill="#5a6b82" fontSize={1.7} letterSpacing={0.3}>
        {captions?.[0] ?? "ASIC PACKAGE ← bits become light here"}
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#5a6b82"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        {captions?.[1] ?? "FACEPLATE → fibre out, laser light in"}
      </text>
    </svg>
    </MapFrame>
  );
}
