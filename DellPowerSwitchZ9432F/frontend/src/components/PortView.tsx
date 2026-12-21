import type { RegionKind, SwitchAnatomy, SwitchRegion, SwitchState } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import {
  LOOK_LABEL,
  airRole,
  cageLook,
  cages,
  describePorts,
  loadOpacity,
  moduleOut,
  opticsBadge,
} from "../ports";

// Data-driven chassis renderer: draws whatever regions the backend sends, so
// a different switch is data (anatomy.py), not code. The plan view has the
// ports at the bottom and the supplies at the top. Given a trace step, the
// 32 cages are drawn from `portOptics`: each is tinted by its optic's watts
// against the most that cage may hold, the 20 W ports are outlined, a
// refused optic is crossed, and the line under them is the sum. The two air
// bands carry arrows in the direction the fans push and say which one is
// the intake.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["air", "supply", "fan", "cpu", "asic", "optics", "ports"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const CAGE = {
  neutral: "#3d4c63",
  fits: "#2f5f9e",
  high: "#8f4f22",
  highEdge: "#f0d9a0",
  refused: "#e0655f",
  link: "#6ab585",
  text: "#eef3fa",
  note: "#8494aa",
};

export function PortView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  state,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: SwitchAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // The trace step being shown. Without one (the anatomy and catalog
  // pages) every cage is drawn neutral, with no arrows and no sum.
  state?: SwitchState | null;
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

  const cageBlock = anatomy.regions.find((r) => r.kind === "optics");
  const sfpBlock = anatomy.regions.find((r) => r.kind === "ports");
  const airBands = anatomy.regions.filter((r) => r.kind === "air");
  const powered = !!state && state.switchOn;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const lookStyle = (id: string) => {
    const look = regionLook?.(id);
    return look
      ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
      : undefined;
  };

  const renderRegion = (r: SwitchRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const out = moduleOut(r.kind, r.id, state);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.95;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    // Blocks with their own drawing inside keep the label on the top line.
    const topLabel = r.kind === "optics" || r.kind === "ports";
    const labelY = topLabel
      ? ry(r) + 2.8
      : out
        ? ry(r) + r.h / 2 - 0.4
        : ry(r) + r.h / 2 + hSize * 0.35;
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={
          (isActive ? "an-region region-active" : "an-region") + (out ? " module-out" : "")
        }
        data-kind={r.kind}
        onClick={(e) => {
          e.stopPropagation();
          onSelect?.(isSel ? null : r.id);
        }}
        onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
        onMouseLeave={() => onHover?.(null, 0, 0)}
        style={lookStyle(r.id)}
      >
        <rect
          x={rx(r)}
          y={ry(r)}
          width={r.w}
          height={r.h}
          rx={0.8}
          fill={isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
          fillOpacity={out ? 0.35 : 1}
          stroke={out ? CAGE.refused : stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          strokeDasharray={out ? "0.9 0.7" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={labelY}
            textAnchor="middle"
            fill={isSel || isActive ? "var(--accent)" : style.text}
            fontSize={hSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
        {out && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h / 2 + 2.1}
            textAnchor="middle"
            fill={CAGE.refused}
            fontSize={1.5}
          >
            {r.kind === "fan" ? "stopped" : "pulled"}
          </text>
        )}
      </g>
    );
  };

  // Arrows in an air band, pointing the way the fans push: up the page
  // (ports toward supplies) on normal airflow, down on reverse.
  const arrows = (band: SwitchRegion) => {
    if (!state) return null;
    const up = state.airflow === "io-to-psu";
    const role = airRole(band.id, state.airflow);
    const cy = ry(band) + band.h / 2;
    const xs = [0, 1, 2, 3].map((i) => rx(band) + 4 + i * 4.2);
    return (
      <g
        key={`${band.id}-air`}
        className={`air-flow air-${role}`}
        pointerEvents="none"
        style={lookStyle(band.id)}
        opacity={powered ? 1 : 0.45}
      >
        {xs.map((x) => (
          <path
            key={x}
            d={
              up
                ? `M ${x} ${cy + 1.9} L ${x} ${cy - 1.3} M ${x - 1} ${cy - 0.3} L ${x} ${cy - 1.9} L ${x + 1} ${cy - 0.3}`
                : `M ${x} ${cy - 1.9} L ${x} ${cy + 1.3} M ${x - 1} ${cy + 0.3} L ${x} ${cy + 1.9} L ${x + 1} ${cy + 0.3}`
            }
            fill="none"
            stroke={KIND_STYLE.air.text}
            strokeWidth={0.35}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ))}
        <text
          className="air-role"
          x={rx(band) + band.w - 2}
          y={cy + 0.6}
          textAnchor="end"
          fill={KIND_STYLE.air.text}
          fontSize={1.7}
          fontWeight={600}
        >
          {role === "intake" ? "intake: air comes in here" : "exhaust: air leaves here"}
        </text>
      </g>
    );
  };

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

      {anatomy.regions.map(renderRegion)}
      {airBands.map(arrows)}

      {/* The faceplate: 32 QSFP56-DD cages, drawn from the trace step. */}
      {cageBlock && (
        <g
          className="cage-strip"
          pointerEvents="none"
          role={state ? "img" : undefined}
          aria-hidden={state ? undefined : true}
          aria-label={state ? describePorts(state) : undefined}
          style={lookStyle(cageBlock.id)}
        >
          {cages(rx(cageBlock), ry(cageBlock), cageBlock.w, cageBlock.h).map((c) => {
            const o = state?.portOptics[c.port - 1];
            const look = o ? cageLook(o) : "unjudged";
            const refused = look === "rejected";
            const high = look === "high";
            const lit = look === "fits" || look === "high" || look === "confirm";
            const fill = refused || look === "empty"
              ? "none"
              : high
                ? CAGE.high
                : lit
                  ? CAGE.fits
                  : CAGE.neutral;
            return (
              <g key={c.port} className={`cage cage-${look}`} data-port={c.port}>
                {o && <title>{`Port ${c.port}: ${o.watts} W optic, ${LOOK_LABEL[look]}`}</title>}
                <rect
                  x={c.x} y={c.y} width={c.w} height={c.h} rx={0.3}
                  fill={fill}
                  fillOpacity={o && lit ? loadOpacity(o) : look === "dark" ? 0.3 : 0.8}
                  stroke={refused ? CAGE.refused : high ? CAGE.highEdge : look === "confirm" ? CAGE.text : "none"}
                  strokeWidth={refused || high ? 0.35 : look === "confirm" ? 0.2 : 0}
                  strokeDasharray={look === "confirm" ? "0.6 0.5" : undefined}
                />
                {refused && (
                  <path
                    d={`M ${c.x + 0.7} ${c.y + 0.7} L ${c.x + c.w - 0.7} ${c.y + c.h - 0.7} M ${c.x + c.w - 0.7} ${c.y + 0.7} L ${c.x + 0.7} ${c.y + c.h - 0.7}`}
                    stroke={CAGE.refused}
                    strokeWidth={0.25}
                    opacity={0.55}
                  />
                )}
                {o && o.watts > 0 && (
                  <text
                    x={c.x + c.w / 2}
                    y={c.y + c.h / 2 + 0.55}
                    textAnchor="middle"
                    fill={CAGE.text}
                    fontSize={1.5}
                    fontWeight={high || refused ? 700 : 400}
                  >
                    {o.watts}
                  </text>
                )}
                {o?.linkUp && (
                  <rect
                    className="cage-link"
                    x={c.x + 0.6} y={c.y + c.h - 0.55} width={c.w - 1.2} height={0.3}
                    fill={CAGE.link}
                  />
                )}
              </g>
            );
          })}
          {state && (
            <text
              className="optics-badge"
              x={rx(cageBlock) + cageBlock.w / 2}
              y={ry(cageBlock) + cageBlock.h - 1.1}
              textAnchor="middle"
              fill={KIND_STYLE.optics.text}
              fontSize={1.75}
              fontWeight={600}
            >
              {opticsBadge(state)}
            </text>
          )}
        </g>
      )}

      {/* The two SFP+ ports, outside the optics budget. */}
      {sfpBlock && (
        <g pointerEvents="none" aria-hidden style={lookStyle(sfpBlock.id)}>
          {[0, 1].map((i) => (
            <rect
              key={i}
              className="cage cage-sfp"
              x={rx(sfpBlock) + 3.4} y={ry(sfpBlock) + 5.4 + i * 5.4}
              width={3.2} height={3.4} rx={0.3}
              fill={CAGE.neutral} fillOpacity={0.8}
            />
          ))}
        </g>
      )}

      <text x={MARGIN} y={H + 2.6} fill={CAGE.note} fontSize={1.6}>
        Plan view, lid off. Numbers in cages are watts
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill={CAGE.note} fontSize={1.6}>
        Ports at the bottom; module positions are illustrative
      </text>
    </svg>
    </MapFrame>
  );
}
