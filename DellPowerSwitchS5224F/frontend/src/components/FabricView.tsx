import type { FabricAnatomy, FabricRegion, FabricState, RegionKind, UplinkRole } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";
import { cages, describeUplinks, ratioBadge, roleAt, sfpOnPairLink } from "../uplinks";

// Data-driven rack renderer: draws whatever regions the backend sends, so a
// different rack is data (anatomy.py), not code. The cables are derived from
// region kinds: every server runs one cable to EACH switch, and every switch
// runs uplinks to every spine. Each switch is drawn with its 24 SFP28 and 4
// QSFP28 cages. Given a trace step, each QSFP28 cage takes the colour of its
// role (to a spine, pair link, pair link with no peer, not forwarding) and a
// badge under the switch's name gives down, up and the ratio; a cable to a
// switch that is not forwarding is drawn dashed and dim.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["spine", "uplink", "switch", "power", "interconnect", "backup", "server"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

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
  // pages) every cable and cage is drawn neutral and no badge is shown.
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
  const forwarding = state ? new Set(state.switchesForwarding) : undefined;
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

  // The left switch has its QSFP28 group on the right, facing its peer.
  const cagesOf = (l: FabricRegion) => cages(rx(l), ry(l), l.w, l.h, leftOf(l));
  const rolesOf = (l: FabricRegion): UplinkRole[] | null =>
    state ? (leftOf(l) ? state.uplinkRolesA : state.uplinkRolesB) : null;
  const badgeOf = (l: FabricRegion) =>
    state
      ? ratioBadge(forwarding!.has(l.id), state.downGbps, state.uplinkGbps, state.oversub)
      : null;
  // Servers this build cables: all of them without a trace.
  const cabled = state ? state.servers : servers.length;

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
    const uncabled = r.kind === "server" && servers.indexOf(r) >= cabled;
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
                opacity: look.opacity * (uncabled ? 0.35 : 1),
                transform: `translate(${look.dx}px, ${look.dy}px)`,
              }
            : uncabled
              ? { opacity: 0.35 }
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
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.kind === "switch" ? 2.6 : r.h < 9 || r.kind === "power" ? r.h / 2 + fontSize * 0.35 : 2.8)}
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
            if (i >= cabled) return null;
            // Server i lands under SFP28 port i: two rows of twelve.
            const cage = cagesOf(l)[i];
            const landing = cage.x + cage.w / 2;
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

      {/* The faceplate: 24 SFP28 and 4 QSFP28 cages on every switch. The
          four QSFP28 cages are the uplink strip, coloured by role. */}
      {leaves.map((l) => {
        const roles = rolesOf(l);
        const badge = badgeOf(l);
        const left = leftOf(l);
        const dim = !!forwarding && !forwarding.has(l.id);
        const look = regionLook?.(l.id);
        return (
          <g
            key={`${l.id}-face`}
            className="uplink-strip"
            pointerEvents="none"
            role={roles ? "img" : undefined}
            aria-hidden={roles ? undefined : true}
            aria-label={roles && badge ? describeUplinks(l.label, roles, badge) : undefined}
            style={
              look
                ? { opacity: look.opacity, transform: `translate(${look.dx}px, ${look.dy}px)` }
                : undefined
            }
          >
            {cagesOf(l).map((c) => {
              if (c.kind === "sfp") {
                const link = !!state && state.pairFormed && sfpOnPairLink(c.index, state.vltiOn, state.vltiPorts);
                return (
                  <rect
                    key={`s${c.index}`}
                    className={link ? "cage cage-link" : "cage cage-sfp"}
                    x={c.x} y={c.y} width={c.w} height={c.h} rx={0.2}
                    fill={link ? "#4fa0c9" : "#c9a94f"}
                    fillOpacity={dim || (state && c.index >= state.servers && !link) ? 0.25 : 0.85}
                  />
                );
              }
              const role: UplinkRole = roles ? roleAt(roles, c.index, left) : "spine";
              const idle = role === "idle";
              return (
                <rect
                  key={`q${c.index}`}
                  className={`cage cage-qsfp cage-${role}`}
                  data-role={roles ? role : undefined}
                  x={c.x} y={c.y} width={c.w} height={c.h} rx={0.25}
                  fill={idle ? "none" : role === "vlti" ? "#4fa0c9" : "#5a4fc9"}
                  fillOpacity={role === "off" ? 0.25 : 0.9}
                  stroke={idle ? "#4fa0c9" : "none"}
                  strokeWidth={idle ? 0.3 : 0}
                  strokeDasharray={idle ? "0.7 0.5" : undefined}
                />
              );
            })}
            {badge && (
              <text
                className="ratio-badge"
                x={rx(l) + l.w / 2}
                y={ry(l) + 6.2}
                textAnchor="middle"
                fill={KIND_STYLE.switch.text}
                fontSize={1.85}
                fontWeight={600}
              >
                {badge}
              </text>
            )}
          </g>
        );
      })}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.6}>
        Drawn side by side; in a rack each switch is 1U, one above the other
      </text>
      <text x={W - MARGIN} y={H + 2.6} textAnchor="end" fill="#8494aa" fontSize={1.6}>
        One cable from each server to each switch
      </text>
    </svg>
    </MapFrame>
  );
}
