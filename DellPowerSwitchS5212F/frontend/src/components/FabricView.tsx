import type { FabricAnatomy, FabricRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven tray renderer: draws whatever regions the backend sends, so a
// different room is data (anatomy.py), not code. The cables are derived from
// region kinds: every server runs one cable to EACH switch, and every switch
// runs uplinks to every upstream box. Each switch is drawn with its 12 SFP28
// and 3 QSFP28 cages; the QSFP28 cages on the pair link are drawn in the
// link's colour. When the trace says which switches are forwarding, a cable
// to a switch that is not forwarding is drawn dashed and dim.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["spine", "uplink", "switch", "power", "interconnect", "backup", "tray", "server"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  forwarding,
  linkPorts = 1,
  camera: tourCamera,
  regionLook,
}: {
  anatomy: FabricAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Switch ids whose ports are forwarding at this trace step. Undefined
  // (the anatomy and catalog pages) draws every cable neutral.
  forwarding?: Set<string>;
  // QSFP28 cages per switch on the VLT pair link (0 before the pair forms).
  linkPorts?: number;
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

  const spines = anatomy.regions.filter((r) => r.kind === "spine");
  const leaves = anatomy.regions.filter((r) => r.kind === "switch");
  const servers = anatomy.regions.filter((r) => r.kind === "server");
  const leftOf = (l: FabricRegion) =>
    leaves.every((o) => o.x >= l.x);

  // Cage geometry inside a switch block: 12 SFP28 in two rows of six on
  // the port side, 3 QSFP28 beside them. The cages on the pair link sit on
  // the side facing the other switch.
  const cages = (l: FabricRegion) => {
    const out: { x: number; y: number; w: number; h: number; qsfp: boolean; link: boolean }[] = [];
    const left = leftOf(l);
    const x0 = rx(l) + 1.2;
    const yTop = ry(l) + l.h - 6.2;
    const sw = 1.5;
    for (let row = 0; row < 2; row++)
      for (let c = 0; c < 6; c++)
        out.push({ x: x0 + c * (sw + 0.45), y: yTop + row * 2.4, w: sw, h: 1.7, qsfp: false, link: false });
    const qx0 = x0 + 6 * (sw + 0.45) + 1.4;
    for (let q = 0; q < 3; q++) {
      // Pair-link cages: the rightmost on the left switch, leftmost on the right.
      const fromInner = left ? 2 - q : q;
      out.push({
        x: qx0 + q * 3.3, y: yTop + 0.4, w: 2.8, h: 3.4, qsfp: true,
        link: fromInner < linkPorts,
      });
    }
    return out;
  };

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // A cable's look: neutral with no trace, bright when its leaf forwards,
  // dashed and dim when the leaf is away or holding its ports down.
  const cable = (leafId: string) => {
    if (!forwarding) return { stroke: "#2b3950", dash: undefined, width: 0.22 };
    return forwarding.has(leafId)
      ? { stroke: "#6ab585", dash: undefined, width: 0.3 }
      : { stroke: "#4a3a3a", dash: "0.9 0.9", width: 0.2 };
  };

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 0.95;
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
          // The bands sit over the cables, translucent, so the cables show
          // through them and the labels stay readable.
          fillOpacity={r.kind === "uplink" ? 0.82 : 1}
          stroke={stroke}
          strokeWidth={isSel || isActive ? 0.5 : 0.25}
          strokeDasharray={r.kind === "tray" ? "1.2 0.9" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.kind === "switch" ? 2.6 : r.h < 9 ? r.h / 2 + fontSize * 0.35 : 2.8)}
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

      {/* Uplinks: every leaf to every spine, each leaf on its own links. */}
      <g fill="none">
        {leaves.map((l) => {
          const c = cable(l.id);
          return spines.map((s) => (
            <line
              key={`${l.id}-${s.id}`}
              x1={mid(l)}
              y1={ry(l)}
              x2={mid(s)}
              y2={ry(s) + s.h}
              stroke={forwarding?.has(l.id) ? "#5a4fc9" : c.stroke}
              strokeWidth={c.width}
              strokeDasharray={c.dash}
            />
          ));
        })}
        {/* The lesson: each server runs one cable to EACH switch. */}
        {servers.map((srv, i) =>
          leaves.map((l) => {
            const c = cable(l.id);
            const landing = rx(l) + 1.2 + (l.w - 12) * ((i + 0.5) / servers.length);
            return (
              <line
                key={`${srv.id}-${l.id}`}
                x1={mid(srv)}
                y1={ry(srv)}
                x2={landing}
                y2={ry(l) + l.h}
                stroke={c.stroke}
                strokeWidth={c.width}
                strokeDasharray={c.dash}
              />
            );
          }),
        )}
      </g>

      {anatomy.regions.map(renderRegion)}

      {/* The faceplate: 12 SFP28 and 3 QSFP28 cages on every switch. */}
      <g pointerEvents="none" aria-hidden="true">
        {leaves.map((l) =>
          cages(l).map((c, i) => (
            <rect
              key={`${l.id}-cage-${i}`}
              className={c.link ? "cage cage-link" : c.qsfp ? "cage cage-qsfp" : "cage cage-sfp"}
              x={c.x}
              y={c.y}
              width={c.w}
              height={c.h}
              rx={0.2}
              fill={c.link ? "#4fa0c9" : c.qsfp ? "#5a4fc9" : "#c9a94f"}
              fillOpacity={forwarding && !forwarding.has(l.id) ? 0.25 : 0.85}
            />
          )),
        )}
      </g>

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ROUTED ABOVE THE TRAY ↑
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        TWO CABLES PER SERVER BELOW ↓
      </text>
    </svg>
    </MapFrame>
  );
}
