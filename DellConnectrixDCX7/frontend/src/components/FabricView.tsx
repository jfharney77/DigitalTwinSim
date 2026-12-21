import { useMemo } from "react";
import type { DeviceRung, FabricAnatomy, FabricRegion, RegionKind, Zone } from "../types";
import { directoryLines, ladder, rungWords, shortName } from "../loginGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven fabric renderer: draws whatever regions the backend sends, so a
// bigger fabric is data (anatomy.py), not code. The device links, the
// blade-to-core paths, the chassis outline and the management spur are all
// derived from region kinds; zone membership, the refused path and the
// stalled regions come from the trace.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// One colour per zone, in the order the backend lists them.
export const ZONE_COLORS = ["#4fb0c9", "#c9a94f", "#b07ad9", "#6ab585"];
const WARN = "#e08a2b";
const REFUSED = "#e0564f";
const NOTIFIED = "#e884c4";

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["host", "storage", "portblade", "core", "control", "service", "manager", "chassis"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

export function FabricView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  zones,
  blockedPath,
  stalled,
  overlay,
  flap,
  rungs,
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
  // Trace overlays: the active zone set (a dot per zone on each member), the
  // [source, destination] of a refused attempt, and regions waiting on credit.
  zones?: Zone[];
  blockedPath?: string[];
  stalled?: Set<string>;
  // Drawn over the regions, inside the map's margin (the FlowLayer's markers).
  overlay?: React.ReactNode;
  // The zoning planner's flapped port and the ports notified of it.
  flap?: { port: string; notified: string[] } | null;
  // DCI-321: each device's login rung, address and directory at this step.
  // Absent, the map draws exactly as it did without them.
  rungs?: DeviceRung[];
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
  const rungOf = useMemo(() => new Map((rungs ?? []).map((d) => [d.device, d])), [rungs]);
  // A screen reader hears the ladder, the address and the directory with the
  // device's name.
  const namedRegions = useMemo(() => {
    if (!rungs?.length) return anatomy.regions;
    const label = (id: string) => anatomy.regions.find((r) => r.id === id)?.label ?? id;
    return anatomy.regions.map((r) => {
      const d = rungOf.get(r.id);
      return d ? { ...r, label: `${r.label}, ${rungWords(d, label)}` } : r;
    });
  }, [anatomy.regions, rungs, rungOf]);
  const a11yMap = useAccessibleMap({
    name: anatomy.name,
    regions: namedRegions,
    active,
    selected,
    onSelect,
    panZoom,
  });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: FabricRegion) => r.x + MARGIN;
  const ry = (r: FabricRegion) => r.y + MARGIN;

  const cy = (r: FabricRegion) => ry(r) + r.h / 2;
  const of = (k: RegionKind) => anatomy.regions.filter((r) => r.kind === k);
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const lit = (r: FabricRegion) => active?.has(r.id) ?? false;

  const hosts = of("host");
  const stores = of("storage");
  const blades = [...of("portblade")].sort((a, b) => a.x - b.x);
  const cores = of("core");
  const services = of("service");
  const managers = of("manager");
  const hostBlade = blades[0];
  const storeBlade = blades[blades.length - 1];

  // The chassis outline: everything that is part of the director.
  const inside = anatomy.regions.filter((r) =>
    ["portblade", "core", "control", "service", "chassis"].includes(r.kind),
  );
  const box = inside.length
    ? {
        x: Math.min(...inside.map(rx)) - 1.4,
        y: Math.min(...inside.map(ry)) - 1.4,
        x2: Math.max(...inside.map((r) => rx(r) + r.w)) + 1.4,
        y2: Math.max(...inside.map((r) => ry(r) + r.h)) + 1.4,
      }
    : null;

  const zoneDots = (r: FabricRegion) =>
    (zones ?? [])
      .map((z, i) => ({ z, i }))
      .filter(({ z }) => z.members.includes(r.id));

  const refusedFrom = blockedPath?.[0] ? byId.get(blockedPath[0]) : undefined;
  const refusedTo = blockedPath?.[1] ? byId.get(blockedPath[1]) : undefined;
  // The refused frame is drawn into the gap between the core blades, which
  // is inside the director and on no delivered path.
  const coresByY = [...cores].sort((a, b) => a.y - b.y);
  const gapY =
    coresByY.length >= 2
      ? (ry(coresByY[0]) + coresByY[0].h + ry(coresByY[1])) / 2
      : null;
  const coreLeft = coresByY.length ? rx(coresByY[0]) : null;

  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  // DCI-321: the ladder to the outside of a device, its address beneath it,
  // and on a host the directory the name server returned. Drawn inside the
  // region's own group, so a tour's layer peel fades them with the device.
  const loginGlyphs = (r: FabricRegion, d: DeviceRung) => {
    const host = d.kind === "host";
    const rungs4 = ladder(d.rung, d.kind, d.sessions);
    const barW = 1.5;
    const barH = Math.min(1.3, (r.h - 1.2) / 4 - 0.35);
    const step = barH + 0.35;
    const bx = host ? rx(r) - barW - 0.7 : rx(r) + r.w + 0.7;
    const bottom = ry(r) + r.h - 0.6;
    const ink = KIND_STYLE[r.kind].stroke;
    const zoneOf = (target: string) =>
      (zones ?? []).findIndex((z) => z.members.includes(r.id) && z.members.includes(target));
    const lines = host && d.rung >= 3 ? directoryLines(d.sees, d.refused) : [];
    const tx = rx(r) + 1.1;
    return (
      <g className="login-glyphs" data-device={d.device} data-rung={d.rung} pointerEvents="none">
        {rungs4.lit.map((on, i) => (
          <rect
            key={i}
            className={on ? "login-rung login-rung-lit" : "login-rung"}
            x={bx}
            y={bottom - (i + 1) * step + 0.35}
            width={barW}
            height={barH}
            rx={0.25}
            fill={on ? "var(--accent)" : "none"}
            stroke={on ? "var(--accent)" : ink}
            strokeOpacity={on ? 1 : 0.45}
            strokeWidth={0.15}
          />
        ))}
        {rungs4.count !== null && (
          <text
            className="login-sessions"
            x={bx + barW / 2}
            y={bottom - 4 * step + 0.35 + barH * 0.82}
            textAnchor="middle"
            fontSize={barH * 0.95}
            fontWeight={700}
            fill={rungs4.count > 0 ? "#0d1420" : "#8494aa"}
          >
            {rungs4.count}
          </text>
        )}
        {d.fcid && (
          <text
            className="login-fcid"
            x={rx(r) + r.w / 2}
            y={ry(r) + r.h + 1.75}
            textAnchor="middle"
            fontSize={1.25}
            fontFamily="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
            letterSpacing={0.12}
            fill="#cdd6e3"
          >
            {d.fcid}
          </text>
        )}
        {lines.length > 0 && (
          <g className="login-directory">
            {/* The card's own ground, clear of the zone dots at the right. */}
            <rect
              x={rx(r) + 0.6}
              y={ry(r) + 3.2}
              width={r.w - 2.9}
              height={1.75 + lines.length * 1.3}
              rx={0.4}
              fill="#0d1420"
              stroke="#2b3950"
              strokeWidth={0.12}
            />
            <text x={tx} y={ry(r) + 4.3} fontSize={1.05} fill="#8494aa" letterSpacing={0.06}>
              Name server says
            </text>
            {lines.map((line, i) => {
              const y = ry(r) + 5.65 + i * 1.3;
              const zi = zoneOf(line.target);
              const name = `${shortName(line.target)} ${byId.get(line.target)?.label ?? ""}`.trim();
              if (!line.struck) {
                return (
                  <text
                    key={line.target}
                    className="login-sees"
                    x={tx}
                    y={y}
                    fontSize={1.12}
                    fill={zi >= 0 ? ZONE_COLORS[zi % ZONE_COLORS.length] : "#cdd6e3"}
                  >
                    {name}
                  </text>
                );
              }
              const short = shortName(line.target);
              return (
                <g key={line.target} className="login-struck">
                  <text x={tx} y={y} fontSize={1.12} fill={REFUSED} textDecoration="line-through">
                    {short}
                  </text>
                  <text x={tx + short.length * 0.72 + 0.7} y={y} fontSize={1.0} fill={REFUSED}>
                    not in directory
                  </text>
                  {/* Tied to the refused path, which leaves this edge. */}
                  <line
                    x1={tx + short.length * 0.72 + 0.7 + 8.4}
                    y1={y - 0.35}
                    x2={rx(r) + r.w}
                    y2={cy(r) + 2}
                    stroke={REFUSED}
                    strokeWidth={0.15}
                  />
                </g>
              );
            })}
          </g>
        )}
      </g>
    );
  };

  const renderRegion = (r: FabricRegion) => {
    const style = KIND_STYLE[r.kind];
    const isSel = r.id === selected;
    const isActive = active?.has(r.id) ?? false;
    const isStalled = stalled?.has(r.id) ?? false;
    const look = regionLook?.(r.id);
    const len = r.label.length || 1;
    const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
    const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
    const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
    const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
    const fontSize = hSize;
    const stroke = isStalled
      ? WARN
      : isSel || isActive
        ? "var(--accent)"
        : style.stroke;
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
          strokeWidth={isSel || isActive || isStalled ? 0.5 : 0.25}
          // A region waiting on credits is drawn dashed in the warning colour.
          strokeDasharray={isStalled ? "1.2 0.9" : undefined}
        />
        {zoneDots(r).map(({ z, i }, n) => (
          <circle
            key={z.name}
            cx={rx(r) + r.w - 1.5 - n * 2.2}
            cy={ry(r) + r.h - 1.5}
            r={0.8}
            fill={ZONE_COLORS[i % ZONE_COLORS.length]}
          >
            <title>{`zone ${z.name}`}</title>
          </circle>
        ))}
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
        {rungOf.has(r.id) && loginGlyphs(r, rungOf.get(r.id)!)}
      </g>
    );
  };

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} fabric map`}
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

      {/* The director's chassis: everything inside it is one switch. */}
      {box && (
        <rect
          x={box.x}
          y={box.y}
          width={box.x2 - box.x}
          height={box.y2 - box.y}
          rx={1.2}
          fill="none"
          stroke="#2b3950"
          strokeWidth={0.3}
        />
      )}

      {/* Device links: each host to the host-side blade, each array port to
          the storage-side blade. Lit when both ends are. */}
      <g fill="none">
        {hostBlade &&
          hosts.map((h) => (
            <line
              key={`${h.id}-link`}
              x1={rx(h) + h.w}
              y1={cy(h)}
              x2={rx(hostBlade)}
              y2={cy(h)}
              stroke={lit(h) && lit(hostBlade) ? "#c9a94f" : "#2b3950"}
              strokeWidth={lit(h) && lit(hostBlade) ? 0.45 : 0.25}
            />
          ))}
        {storeBlade &&
          stores.map((s) => (
            <line
              key={`${s.id}-link`}
              x1={rx(storeBlade) + storeBlade.w}
              y1={cy(s)}
              x2={rx(s)}
              y2={cy(s)}
              stroke={lit(s) && lit(storeBlade) ? "#6ab585" : "#2b3950"}
              strokeWidth={lit(s) && lit(storeBlade) ? 0.45 : 0.25}
            />
          ))}
        {/* Blade to core, over the backplane: every port blade reaches both
            core routing blades. */}
        {blades.map((b) =>
          cores.map((c) => {
            const on = lit(b) && lit(c);
            const left = b.x < c.x;
            return (
              <line
                key={`${b.id}-${c.id}`}
                x1={left ? rx(b) + b.w : rx(b)}
                y1={cy(c)}
                x2={left ? rx(c) : rx(c) + c.w}
                y2={cy(c)}
                stroke={on ? "#5a4fc9" : "#2b3950"}
                strokeWidth={on ? 0.45 : 0.25}
              />
            );
          }),
        )}
        {/* Management reaches the fabric services; no frame passes through. */}
        {managers.map((m) => {
          const svc = [...services].sort((a, b) => b.x - a.x)[0];
          if (!svc) return null;
          return (
            <line
              key={`${m.id}-spur`}
              x1={rx(m)}
              y1={cy(m)}
              x2={rx(svc) + svc.w}
              y2={cy(m)}
              stroke={lit(m) ? "#4fa0c9" : "#2b3950"}
              strokeWidth={0.25}
              strokeDasharray="0.8 0.8"
            />
          );
        })}
      </g>

      {anatomy.regions.map(renderRegion)}

      {overlay}

      {/* The zoning planner: the flapped port, dashed, and a solid ring on
          each port the fabric notifies. */}
      {flap &&
        [flap.port, ...flap.notified].map((id) => {
          const r = byId.get(id);
          if (!r) return null;
          const flapped = id === flap.port;
          return (
            <rect
              key={`flap-${id}`}
              className={flapped ? "flap-source" : "flap-ring"}
              x={rx(r) - 0.8}
              y={ry(r) - 0.8}
              width={r.w + 1.6}
              height={r.h + 1.6}
              rx={1.2}
              fill="none"
              stroke={flapped ? REFUSED : NOTIFIED}
              strokeWidth={0.55}
              strokeDasharray={flapped ? "1.2 0.9" : undefined}
              pointerEvents="none"
            />
          );
        })}

      {/* An attempt the fabric refused: drawn from sender toward the
          destination and stopped inside the director. */}
      {refusedFrom && refusedTo && hostBlade && gapY !== null && coreLeft !== null && (
        <g className="refused-path" pointerEvents="none">
          <polyline
            points={`${rx(refusedFrom) + refusedFrom.w},${cy(refusedFrom) + 2} ${
              rx(hostBlade) + hostBlade.w / 2
            },${cy(refusedFrom) + 2} ${rx(hostBlade) + hostBlade.w + 2.5},${gapY} ${
              coreLeft + 1.5
            },${gapY}`}
            fill="none"
            stroke={REFUSED}
            strokeWidth={0.45}
            strokeDasharray="1.1 0.8"
          />
          <g
            transform={`translate(${coreLeft + 1.5} ${gapY})`}
            stroke={REFUSED}
            strokeWidth={0.5}
          >
            <line x1={-0.9} y1={-0.9} x2={0.9} y2={0.9} />
            <line x1={-0.9} y1={0.9} x2={0.9} y2={-0.9} />
          </g>
          <text
            x={coreLeft + 3.4}
            y={gapY + 0.5}
            fill={REFUSED}
            fontSize={1.35}
            letterSpacing={0.1}
          >
            discarded: no shared zone
          </text>
        </g>
      )}

      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        HOSTS → DIRECTOR → STORAGE
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        CONTROL PLANE ABOVE: NO I/O
      </text>
    </svg>
    </MapFrame>
  );
}
