import type { ConsoleAnatomy, ConsoleRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven map renderer: draws whatever regions the backend sends, so a
// different fleet is data (anatomy.py), not code. The links are derived from
// region kinds and positions:
//   - each catalog down into the console;
//   - the console down to each of its services;
//   - the management network: one bus under the services with a drop to every
//     iDRAC. The console reaches a server here and nowhere else;
//   - each iDRAC to the host directly beneath it;
//   - the data path: each host down to its group and its group down to the
//     workload it serves. Nothing from the console touches these lines.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["catalog", "console", "inventory", "baseline", "report", "jobs", "config", "group", "idrac", "server", "workload"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const SERVICE_KINDS: RegionKind[] = ["inventory", "baseline", "report", "jobs", "config"];
const REBOOT = "#f6d488"; // a host that is down for its planned reboot (5.1:1 on a lit block, DCI-035)

export function FleetView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  rebooting,
  staged,
}: {
  anatomy: ConsoleAnatomy;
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
  // Trace mode: host regions down for a planned reboot, and iDRAC regions
  // holding an update in their job queue.
  rebooting?: Set<string>;
  staged?: Set<string>;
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
  const rx = (r: ConsoleRegion) => r.x + MARGIN;
  const ry = (r: ConsoleRegion) => r.y + MARGIN;
  const mid = (r: ConsoleRegion) => rx(r) + r.w / 2;

  const isOn = (r: ConsoleRegion) => active?.has(r.id) ?? false;
  const isDown = (r: ConsoleRegion) => rebooting?.has(r.id) ?? false;
  const of = (...kinds: RegionKind[]) =>
    anatomy.regions.filter((r) => kinds.includes(r.kind));
  const console_ = of("console")[0];
  const catalogs = of("catalog");
  const services = of(...SERVICE_KINDS);
  const idracs = of("idrac");
  const hosts = of("server");
  const groups = of("group");
  const workloads = of("workload");

  // Which region of `pool` sits in the same column as `r` (its centre lies
  // inside the other's width).
  const under = (r: ConsoleRegion, pool: ConsoleRegion[]) =>
    pool.find((p) => p.x <= r.x + r.w / 2 && r.x + r.w / 2 <= p.x + p.w);

  const servicesBottom = services.length
    ? Math.max(...services.map((s) => ry(s) + s.h))
    : 0;
  const idracTop = idracs.length ? Math.min(...idracs.map((i) => ry(i))) : 0;
  const busY = (servicesBottom + idracTop) / 2;
  const anyIdracLit = !!console_ && isOn(console_) && idracs.some(isOn);

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  const renderRegion = (r: ConsoleRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = isOn(r);
    const down = isDown(r);
    const queued = staged?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.0;
    const stroke = down ? REBOOT : isSel || isActive ? "var(--accent)" : style.stroke;
    const textFill = down ? REBOOT : isSel || isActive ? "var(--accent)" : style.text;
    return (
      <g
        key={r.id}
        {...a11yMap.region(r.id)}
        className={isActive ? "an-region region-active" : "an-region"}
        data-kind={r.kind}
        data-down={down ? "true" : undefined}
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
          strokeWidth={down || isSel || isActive ? 0.5 : 0.25}
          // A host that is down for its reboot is drawn dashed; a group is a
          // label for its servers, not a box that holds anything.
          strokeDasharray={down ? "1.2 0.9" : r.kind === "group" ? "0.6 0.6" : undefined}
        />
        {showLabel && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + (r.h < 8 ? r.h / 2 + hSize * 0.35 : 2.8)}
            textAnchor="middle"
            fill={textFill}
            fontSize={hSize}
            letterSpacing={0.12}
          >
            {r.label}
          </text>
        )}
        {r.kind === "server" && (
          <text
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h - 2.2}
            textAnchor="middle"
            fill={down ? REBOOT : "#8fb89c"}
            // A dark halo: the tag sits on the server's fill, lit or not (DCI-035).
            stroke="#0d1420"
            strokeWidth={0.45}
            strokeLinejoin="round"
            paintOrder="stroke"
            fontSize={1.45}
            letterSpacing={0.15}
          >
            {down ? "REBOOTING" : "serving"}
          </text>
        )}
        {queued && (
          <circle
            cx={rx(r) + r.w - 1.3}
            cy={ry(r) + 1.3}
            r={0.65}
            fill="#6ab585"
          >
            <title>An update is waiting in this iDRAC's job queue</title>
          </circle>
        )}
      </g>
    );
  };

  const wire = (lit: boolean, colour: string) => ({
    stroke: lit ? colour : "#2b3950",
    strokeWidth: lit ? 0.45 : 0.2,
  });

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name}: one console over six servers in three groups`}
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

      {/* Catalogs feed the console. */}
      {console_ &&
        catalogs.map((c) => (
          <line
            key={`cat-${c.id}`}
            x1={mid(c)}
            y1={ry(c) + c.h}
            x2={mid(c)}
            y2={ry(console_)}
            {...wire(isOn(c) && isOn(console_), "#8a7ab5")}
          />
        ))}
      {/* The console's services hang beneath it. */}
      {console_ &&
        services.map((s) => (
          <line
            key={`svc-${s.id}`}
            x1={mid(s)}
            y1={ry(console_) + console_.h}
            x2={mid(s)}
            y2={ry(s)}
            {...wire(isOn(s) && isOn(console_), "#8f7fff")}
          />
        ))}
      {/* The management network: the only road from the console to a server,
          and it ends at the iDRAC. */}
      {console_ && idracs.length > 0 && (
        <g>
          <line
            x1={Math.min(...idracs.map(mid))}
            y1={busY}
            x2={Math.max(...idracs.map(mid))}
            y2={busY}
            {...wire(anyIdracLit, "#4fa08a")}
          />
          {services
            .filter((s) => s.kind === "inventory" || s.kind === "jobs")
            .map((s) => (
              <line
                key={`trunk-${s.id}`}
                x1={mid(s)}
                y1={ry(s) + s.h}
                x2={mid(s)}
                y2={busY}
                {...wire(anyIdracLit && isOn(s), "#4fa08a")}
              />
            ))}
          {idracs.map((i) => (
            <line
              key={`drop-${i.id}`}
              x1={mid(i)}
              y1={busY}
              x2={mid(i)}
              y2={ry(i)}
              {...wire(isOn(console_) && isOn(i), "#4fa08a")}
            />
          ))}
          <text
            x={Math.max(...idracs.map(mid)) + 1}
            y={busY - 0.7}
            textAnchor="end"
            fill="#6f9a92"
            fontSize={1.35}
            letterSpacing={0.2}
          >
            management network
          </text>
        </g>
      )}
      {/* iDRAC to its own host. */}
      {idracs.map((i) => {
        const host = under(i, hosts);
        if (!host) return null;
        return (
          <line
            key={`bmc-${i.id}`}
            x1={mid(i)}
            y1={ry(i) + i.h}
            x2={mid(i)}
            y2={ry(host)}
            {...wire(isOn(i) && isOn(host), "#4fa08a")}
          />
        );
      })}
      {/* The data path: host to its group to the service it carries. It is
          drawn dim only while that host is down. */}
      {hosts.map((h) => {
        const g = under(h, groups);
        if (!g) return null;
        const up = !isDown(h);
        return (
          <line
            key={`data-${h.id}`}
            x1={mid(h)}
            y1={ry(h) + h.h}
            x2={mid(h)}
            y2={ry(g)}
            stroke={up ? "#c48ac4" : "#2b3950"}
            strokeWidth={up ? 0.4 : 0.2}
            strokeDasharray="1 0.8"
          />
        );
      })}
      {groups.map((g) => {
        const w = under(g, workloads);
        if (!w) return null;
        const up = hosts.some((h) => under(h, [g]) && !isDown(h));
        return (
          <line
            key={`svcpath-${g.id}`}
            x1={mid(g)}
            y1={ry(g) + g.h}
            x2={mid(g)}
            y2={ry(w)}
            stroke={up ? "#c48ac4" : "#2b3950"}
            strokeWidth={up ? 0.4 : 0.2}
            strokeDasharray="1 0.8"
          />
        );
      })}

      {anatomy.regions.map(renderRegion)}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        MANAGES ↓ — console to iDRAC, never the traffic
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        SERVES ↓ — the data path
      </text>
    </svg>
    </MapFrame>
  );
}
