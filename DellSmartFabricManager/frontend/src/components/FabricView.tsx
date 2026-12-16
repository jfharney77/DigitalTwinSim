import type { FabricAnatomy, FabricRegion, LinkState, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different fabric is data (anatomy.py), not code. The lines are derived
// from region kinds, positions and the link tables:
//   - the manager's pipeline: each stage down to the next;
//   - the control spurs: from the manager across to the out-of-band strip,
//     and from the strip along each switch tier with a drop to every switch.
//     Dashed, because nothing but management travels on them;
//   - the fabric mesh: one line per leaf-to-spine cable. With a trace step's
//     link table the line goes where the cable really is and is coloured by
//     the manager's verdict; without one it follows the blueprint;
//   - each leaf down to its rack: the rest of the data path.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["blueprint", "intent", "derive", "validate", "deploy", "monitor", "integration", "mgmtnet", "spine", "leaf", "endpoint"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const PIPELINE: RegionKind[] = ["blueprint", "intent", "derive", "validate", "deploy", "monitor"];
const MANAGER: RegionKind[] = [...PIPELINE, "integration"];
const CONTROL = "#4fa08a"; // management traffic
const MISMATCH = "#e0624f"; // a link the manager has read and found miscabled
const MATCH = "#6ab585"; // read, and where the blueprint says
const TRAFFIC = "#c48ac4"; // carrying packets
const FLAPPING = "#d9a441"; // a port going up and down

const portNumber = (port: string) => Number(port.split("/")[1] ?? 1);

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  links,
  port,
}: {
  anatomy: FabricAnatomy;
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
  // Trace mode: the link table of the current step. Each cable is drawn
  // where it really is, and coloured by what the manager knows about it.
  links?: LinkState[];
  // The hand-fix scenario: one link whose leaf port is flapping or shut.
  port?: { link: string; state: "up" | "flapping" | "shut" };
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
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));

  const isOn = (r: FabricRegion) => active?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  const manager = of(...MANAGER);
  const oob = of("mgmtnet")[0];
  const spines = of("spine");
  const leaves = of("leaf");
  const racks = of("endpoint");

  // Where a numbered port sits along a switch's edge.
  const spinePorts = Math.max(leaves.length, 1);
  const leafPorts = Math.max(spines.length, 1);
  const spinePortX = (s: FabricRegion, port: string) =>
    rx(s) + (s.w * portNumber(port)) / (spinePorts + 1);
  const leafPortX = (l: FabricRegion, port: string) =>
    rx(l) + (l.w * portNumber(port)) / (leafPorts + 1);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = isOn(r);
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
    const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
    const textFill = isSel || isActive ? "var(--accent)" : style.text;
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
          // The integration block's mechanism is unpublished: drawn dashed.
          strokeDasharray={r.kind === "integration" ? "0.8 0.6" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h / 2 + hSize * 0.35}
            textAnchor="middle"
            fill={textFill}
            fontSize={hSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
      </g>
    );
  };

  const wire = (lit: boolean, colour: string) => ({
    stroke: lit ? colour : "#2b3950",
    strokeWidth: lit ? 0.45 : 0.2,
  });

  // The manager's outline: the column is one appliance.
  const mx0 = manager.length ? Math.min(...manager.map(rx)) - 1.2 : 0;
  const my0 = manager.length ? Math.min(...manager.map(ry)) - 2.6 : 0;
  const mx1 = manager.length ? Math.max(...manager.map((r) => rx(r) + r.w)) + 1.2 : 0;
  const my1 = manager.length ? Math.max(...manager.map((r) => ry(r) + r.h)) + 1.2 : 0;

  // Pipeline arrows: bottom of each stage to the top of the next one.
  const stages = PIPELINE.map((k) => of(k)).filter((rs) => rs.length > 0);
  const pipeline: { x: number; y1: number; y2: number; lit: boolean; key: string }[] = [];
  stages.slice(0, -1).forEach((rs, i) => {
    const next = stages[i + 1];
    const y1 = Math.max(...rs.map((r) => ry(r) + r.h));
    const y2 = Math.min(...next.map(ry));
    rs.forEach((r) => {
      const below =
        next.find((n) => n.x <= r.x + r.w / 2 && r.x + r.w / 2 <= n.x + n.w) ??
        (next.length === 1 ? next[0] : undefined);
      // A stage narrower than the one above hangs under its own column.
      const x = below ? (below.w < r.w ? mid(below) : mid(r)) : mid(r);
      pipeline.push({
        x,
        y1,
        y2,
        lit: isOn(r) && (below ? isOn(below) : false),
        key: `${r.id}-down`,
      });
    });
  });

  const tiers = [spines, leaves].filter((t) => t.length > 0);
  const oobLit = !!oob && isOn(oob);

  const meshLines = (links ?? []).map((l) => {
    const leaf = byId.get(l.leaf);
    const spine = byId.get(l.cabledSpine);
    if (!leaf || !spine) return null;
    const fault = port && port.link === l.id && port.state !== "up" ? port.state : null;
    const colour = fault
      ? fault === "flapping"
        ? FLAPPING
        : MISMATCH
      : l.carrying
      ? TRAFFIC
      : l.status === "mismatch"
        ? MISMATCH
        : l.status === "match"
          ? MATCH
          : "#3a4352";
    return (
      <line
        key={`mesh-${l.id}`}
        className={fault ? `link-${fault}` : l.status === "mismatch" ? "link-mismatch" : "link"}
        data-status={l.status}
        x1={leafPortX(leaf, l.leafPort)}
        y1={ry(leaf)}
        x2={spinePortX(spine, l.cabledPort)}
        y2={ry(spine) + spine.h}
        stroke={colour}
        strokeWidth={l.carrying || l.status !== "unread" ? 0.45 : 0.25}
        strokeDasharray={l.status === "mismatch" || fault ? "1.2 0.9" : undefined}
      >
        <title>
          {`${l.leaf} ${l.leafPort}: blueprint ${l.blueprintSpine} ${l.blueprintPort}, ${
            l.status === "unread" ? "not read yet" : `read as ${l.observedSpine} ${l.observedPort}`
          }`}
        </title>
      </line>
    );
  });

  const planLines = anatomy.links.map((l) => {
    const leaf = byId.get(l.leaf);
    const spine = byId.get(l.spine);
    if (!leaf || !spine) return null;
    return (
      <line
        key={`plan-${l.id}`}
        className="link"
        x1={leafPortX(leaf, l.leafPort)}
        y1={ry(leaf)}
        x2={spinePortX(spine, l.spinePort)}
        y2={ry(spine) + spine.h}
        stroke="#3a4352"
        strokeWidth={0.25}
      />
    );
  });

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: the manager on the left, a two-spine four-leaf fabric on the right, the management network between them`}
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

      {manager.length > 0 && (
        <g>
          <rect
            x={mx0}
            y={my0}
            width={mx1 - mx0}
            height={my1 - my0}
            rx={1.2}
            fill="none"
            stroke="#2b3950"
            strokeWidth={0.25}
            strokeDasharray="0.8 0.8"
          />
          <text x={mx0 + 1} y={my0 + 1.7} fill="#8494aa" fontSize={1.35} letterSpacing={0.2}>
            SmartFabric Manager
          </text>
        </g>
      )}

      {pipeline.map((p) => (
        <line key={p.key} x1={p.x} y1={p.y1} x2={p.x} y2={p.y2} {...wire(p.lit, "#8f7fff")} />
      ))}

      {/* Control spurs: manager to the out-of-band strip, strip to switches. */}
      {oob &&
        of("validate", "deploy", "monitor").map((m) => {
          const y = ry(m) + m.h / 2;
          const inStrip = y >= ry(oob) && y <= ry(oob) + oob.h;
          // A block below the strip leaves from its top and runs through
          // the gap above it, so the spur never crosses a neighbour.
          const points = inStrip
            ? `${rx(m) + m.w},${y} ${rx(oob)},${y}`
            : `${rx(m) + m.w - 1},${ry(m)} ${rx(m) + m.w - 1},${ry(m) - 1.5} ${mid(oob)},${
                ry(m) - 1.5
              } ${mid(oob)},${ry(oob) + oob.h}`;
          return (
            <polyline
              key={`spur-${m.id}`}
              fill="none"
              points={points}
              {...wire(oobLit && isOn(m), CONTROL)}
              strokeDasharray="1 0.8"
            />
          );
        })}
      {oob &&
        tiers.map((tier, i) => {
          const y = Math.min(...tier.map(ry)) - 1.5;
          const anyLit = oobLit && tier.some(isOn);
          return (
            <g key={`bus-${i}`}>
              <line
                x1={rx(oob) + oob.w}
                y1={y}
                x2={Math.max(...tier.map((s) => rx(s) + 1.2))}
                y2={y}
                {...wire(anyLit, CONTROL)}
                strokeDasharray="1 0.8"
              />
              {tier.map((s) => (
                <line
                  key={`drop-${s.id}`}
                  x1={rx(s) + 1.2}
                  y1={y}
                  x2={rx(s) + 1.2}
                  y2={ry(s)}
                  {...wire(oobLit && isOn(s), CONTROL)}
                  strokeDasharray="1 0.8"
                />
              ))}
            </g>
          );
        })}

      {/* The fabric mesh. */}
      {links ? meshLines : planLines}

      {/* Leaf down to its rack. */}
      {leaves.map((leaf) => {
        const rack = racks.find((r) => r.x <= leaf.x + leaf.w / 2 && leaf.x + leaf.w / 2 <= r.x + r.w);
        if (!rack) return null;
        const lit = isOn(rack) && isOn(leaf);
        return (
          <line
            key={`down-${leaf.id}`}
            x1={mid(leaf)}
            y1={ry(leaf) + leaf.h}
            x2={mid(leaf)}
            y2={ry(rack)}
            stroke={lit ? TRAFFIC : "#2b3950"}
            strokeWidth={lit ? 0.45 : 0.2}
            strokeDasharray="1 0.8"
          />
        );
      })}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        DECLARES, CHECKS, PUSHES → over the management network only
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        FORWARDS ↕ the data path
      </text>
    </svg>
    </MapFrame>
  );
}
