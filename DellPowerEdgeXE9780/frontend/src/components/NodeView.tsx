import type { NodeAnatomy, NodeRegion, PowerOnState, RegionKind } from "../types";
import { BANK_WATTS, bankBar, lanes, streaks } from "../nodeGlyphs";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven node floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during power-on playback.
// The baseboard wiring is drawn from `anatomy.links`: one line between the
// centres of each linked pair of regions. NVLink lines turn bright once
// `nvlinkLive`; the GPU-to-SuperNIC-to-port lines once `fabricLive`.
//
// With a trace `state` (the power-on page only) three more layers are drawn
// from fields the trace already carries (DCI-156, arithmetic in
// ../nodeGlyphs.ts): each GPU's lane out to its own port, air streaks from the
// GPU fans, and a bar for one bank of supplies. With no state, as on the
// anatomy page and in the tour, none of them is drawn.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["gpu", "nvswitch", "supernic", "fabricport", "compute", "slot", "storage", "airflow", "power", "management"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The three trace layers take their colours from the same palette: the lanes
// from the port kind, the streaks from the fan kind, the bar from the supply
// kind, the hatch from the slot kind.
const LANE_COLOR = KIND_STYLE.fabricport.text;
const AIR_COLOR = KIND_STYLE.airflow.text;
const BANK_COLOR = KIND_STYLE.power.text;
const BANK_EDGE = KIND_STYLE.power.stroke;
const HATCH_COLOR = KIND_STYLE.slot.text;
const PORTS = 8; // the lanes go solid when every on-board port is up
const DOWN_COLOR = "#a9b1bf"; // a road that is down
const DETOUR_COLOR = "#f2b84b";

// The corners of a detour: [gpu, switches, other gpu, its SuperNIC, its port].
// It runs along the two GPUs' rows and crosses between them inside the switch
// block, so it does not cut across other parts.
function detourPoints(regions: (NodeRegion | undefined)[]): [number, number][] | null {
  const [from, sw, to, nic, port] = regions;
  if (!from || !sw || !to || !nic || !port) return null;
  const mid = (r: NodeRegion): [number, number] => [r.x + r.w / 2, r.y + r.h / 2];
  const y0 = mid(from)[1] + 0.9;
  // The other GPU's share of the road starts in the switches and ends on its
  // SuperNIC's row, so seven detours stay seven lines.
  const y1 = nic.y + nic.h - 0.4;
  const x = sw.x + sw.w / 2;
  return [
    [from.x + from.w, y0],
    [x, y0],
    [x, y1],
    [nic.x + nic.w / 2, y1],
    [port.x + port.w / 2, y1],
  ];
}

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  nvlinkLive,
  fabricLive,
  state,
}: {
  anatomy: NodeAnatomy;
  // The trace step being shown. Only the power-on page passes it; with it the
  // lanes, the air streaks and the supply-bank bar are drawn.
  state?: PowerOnState | null;
  // True once the trace has joined the GPUs: the NVLink lines draw bright.
  nvlinkLive?: boolean;
  // True once the on-board ports are up: each GPU's road out draws bright.
  fabricLive?: boolean;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region look for the layer peel. Without them the
  // floorplan draws exactly as before.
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
  const rx = (r: NodeRegion) => r.x + MARGIN;
  const ry = (r: NodeRegion) => r.y + MARGIN;
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));

  // The trace layers. Everything is read from `state` and the anatomy.
  const stepActive = new Set(state?.activeRegions ?? []);
  // A scenario step names the road that is down and the roads taken instead.
  const dead = new Set(state?.deadRegions ?? []);
  const detours = state?.detourPaths ?? [];
  const deadGpu = (from: string) =>
    anatomy.links.some((l) => l.kind === "fabric" && l.a === from && dead.has(l.b));
  const roads = state
    ? lanes(anatomy, stepActive).filter((lane) => !deadGpu(lane.gpu))
    : [];
  const lanesSolid = !!state && (state.gpuFabricPortsUp >= PORTS || dead.size > 0);
  const slots = anatomy.regions.filter((r) => r.kind === "slot");
  const ports = anatomy.regions.filter((r) => r.kind === "fabricport");
  // The trace's fan percent covers the CPU fans too, so only GPU fan banks
  // the step lists as running blow streaks across the tray.
  const gpuFans = anatomy.regions.filter(
    (r) => r.kind === "airflow" && r.id.startsWith("gpu-fans") && stepActive.has(r.id),
  );
  // Streaks stop at the first column past the GPUs (the NVLink switches,
  // on the way to the SuperNICs) and skip the rows the GPU labels sit on.
  const pastGpus = anatomy.regions.filter((r) => r.kind === "nvswitch" || r.kind === "supernic");
  const labelRows = anatomy.regions
    .filter((r) => r.kind === "gpu")
    .map((r) => ({ y0: r.y + 0.4, y1: r.y + 3.4 }));
  const air =
    state && pastGpus.length > 0
      ? streaks(state.fanPercent, gpuFans, Math.min(...pastGpus.map((r) => r.x)), labelRows)
      : [];
  const psus = anatomy.regions.filter((r) => r.kind === "power");
  const bank = state && psus.length >= 2 ? bankBar(state.powerWatts, state.fanWatts, BANK_WATTS) : null;
  const hatchId = `slot-hatch-${anatomy.id}`;
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} floorplan`}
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
      {/* The wiring sits under the blocks so each line ends at a block's
          edge. Every line joins two parts of the GPU baseboard; none runs
          up to the host's card slots. */}
      {state && (
        <g className="fabric-lanes" pointerEvents="none">
          {roads.flatMap((lane) =>
            lane.hops.map((h) => {
              const a = byId.get(h.from);
              const b = byId.get(h.to);
              if (!a || !b || !(h.lit || lanesSolid)) return null;
              return (
                <line
                  key={`${h.from}-${h.to}`}
                  className={lanesSolid ? "fabric-lane lane-solid" : "fabric-lane lane-lit"}
                  data-lane={lane.gpu}
                  x1={rx(a) + a.w / 2}
                  y1={ry(a) + a.h / 2}
                  x2={rx(b) + b.w / 2}
                  y2={ry(b) + b.h / 2}
                  stroke={LANE_COLOR}
                  strokeOpacity={lanesSolid ? 0.34 : 0.2}
                  strokeWidth={1.3}
                  strokeLinecap={lanesSolid ? "round" : "butt"}
                  strokeDasharray={lanesSolid ? undefined : "2.4 1.4"}
                />
              );
            }),
          )}
        </g>
      )}
      <g className="board-links" pointerEvents="none">
        {anatomy.links.map((l) => {
          const a = byId.get(l.a);
          const b = byId.get(l.b);
          if (!a || !b) return null;
          const look = regionLook?.(l.a);
          const live = l.kind === "nvlink" ? !!nvlinkLive : !!fabricLive;
          const color = l.kind === "nvlink" ? "#5a9ad6" : "var(--accent)";
          const down = l.kind === "fabric" && dead.has(l.b);
          return (
            <line
              key={l.id}
              x1={rx(a) + a.w / 2}
              y1={ry(a) + a.h / 2}
              x2={rx(b) + b.w / 2}
              y2={ry(b) + b.h / 2}
              className={down ? "board-link link-down" : undefined}
              stroke={down ? DOWN_COLOR : live ? color : "#3a4a5e"}
              strokeOpacity={down ? 0.9 : live ? 0.8 : 0.45}
              strokeWidth={down ? 0.5 : live ? 0.34 : 0.18}
              strokeDasharray={down || live ? undefined : "0.8 0.8"}
              style={look ? { opacity: look.opacity } : undefined}
            />
          );
        })}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const isDown = dead.has(r.id);
        const stroke = isDown
          ? DOWN_COLOR
          : isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={
              isDown ? "an-region region-down" : isActive ? "an-region region-active" : "an-region"
            }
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
              fill={isDown ? "#2a2f37" : isActive ? KIND_ACTIVE_FILL[r.kind] : style.fill}
              stroke={stroke}
              strokeWidth={isSel || isActive || isDown ? 0.5 : 0.25}
              strokeDasharray={isDown ? "1 0.6" : undefined}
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
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
                textAnchor="middle"
                fill={isDown ? DOWN_COLOR : isSel || isActive ? "var(--accent)" : style.text}
                fontSize={fontSize}
                letterSpacing={0.12}
              >
                {r.label}
              </text>
            )}
          </g>
        );
      })}
      {detours.length > 0 && (
        // Over NVLink: out of the dead port's GPU, down the switch block to
        // the other GPU's row, then out along that GPU's own road.
        <g className="detours" pointerEvents="none">
          {detours.map((path) => {
            const points = detourPoints(path.map((id) => byId.get(id)));
            if (!points) return null;
            return (
              <polyline
                key={path.join(">")}
                className="detour-path"
                points={points.map(([x, y]) => `${x + MARGIN},${y + MARGIN}`).join(" ")}
                fill="none"
                stroke={DETOUR_COLOR}
                strokeWidth={0.45}
                strokeDasharray="1.2 0.8"
              />
            );
          })}
        </g>
      )}
      {state && lanesSolid && slots.length > 0 && (
        // From the step the ports come up, the host's card slots are marked:
        // every lane is complete and none of them touches a slot.
        <g className="slot-hatch" pointerEvents="none">
          <defs>
            <pattern
              id={hatchId}
              width={1.6}
              height={1.6}
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <rect x={0} y={0} width={0.3} height={1.6} fill={HATCH_COLOR} />
            </pattern>
          </defs>
          {slots.map((r) => (
            <rect
              key={r.id}
              className="slot-hatch-fill"
              x={rx(r) + 0.5}
              y={ry(r) + 4}
              width={r.w - 1}
              height={r.h - 4.6}
              fill={`url(#${hatchId})`}
              opacity={0.28}
            />
          ))}
          <text
            className="slot-hatch-note"
            x={(Math.min(...slots.map(rx)) + Math.max(...slots.map((r) => rx(r) + r.w))) / 2}
            y={Math.max(...slots.map((r) => ry(r) + r.h)) + 2.6}
            textAnchor="middle"
            fill={HATCH_COLOR}
            fontSize={1.5}
            letterSpacing={0.1}
          >
            not on any GPU&apos;s road
          </text>
        </g>
      )}
      {state && lanesSolid && ports.length > 0 && (() => {
        // One tag for the eight lanes, bracketed to the port column's edge.
        const right = Math.max(...ports.map((r) => rx(r) + r.w));
        const top = Math.min(...ports.map(ry));
        const bottom = Math.max(...ports.map((r) => ry(r) + r.h));
        return (
          <g className="lane-tag" pointerEvents="none">
            <path
              d={`M${right + 0.4} ${top} H${right + 1.2} V${bottom + 1.6} H${right + 0.4}`}
              fill="none"
              stroke={LANE_COLOR}
              strokeOpacity={0.7}
              strokeWidth={0.2}
            />
            <text
              x={right}
              y={bottom + 2.1}
              textAnchor="end"
              fill={LANE_COLOR}
              fontSize={1.5}
              letterSpacing={0.1}
            >
              {`${state.pcieSlotsUsedForGpuNetworking} PCIe slots crossed`}
            </text>
          </g>
        );
      })()}
      {air.length > 0 && state && (
        // Air from the GPU fans toward the SuperNICs. More and brighter
        // streaks at a higher fan speed, and they move faster (styles.css
        // holds them still under prefers-reduced-motion).
        <g
          className="air-streaks"
          pointerEvents="none"
          data-streaks={air.length}
          style={{ ["--air-seconds" as string]: `${(54 / Math.max(state.fanPercent, 1)).toFixed(2)}s` }}
        >
          {air.map((k, i) => (
            <g key={i} className="air-streak" opacity={k.opacity}>
              <line
                className="air-streak-line"
                x1={k.x1 + MARGIN}
                y1={k.y1 + MARGIN}
                x2={k.x2 + MARGIN - 0.3}
                y2={k.y2 + MARGIN}
                stroke={AIR_COLOR}
                strokeWidth={0.32}
              />
              <path
                d={`M${k.x2 + MARGIN - 1.1} ${k.y2 + MARGIN - 0.6} L${k.x2 + MARGIN} ${k.y2 + MARGIN} L${k.x2 + MARGIN - 1.1} ${k.y2 + MARGIN + 0.6}`}
                fill="none"
                stroke={AIR_COLOR}
                strokeWidth={0.32}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </g>
          ))}
        </g>
      )}
      {bank && state && (() => {
        // One bank of six supplies as the full scale; the server's draw fills
        // it, fans first. The bar sits in the first bank's block and the
        // reading in the second's.
        const a = psus[0];
        const b = psus[1];
        const x = rx(a) + 1.5;
        const w = a.w - 3;
        const y = ry(a) + 3.7;
        const fanW = w * bank.fanFrac;
        const restW = w * bank.restFrac;
        return (
          <g className="bank-bar" pointerEvents="none">
            <rect
              className="bank-bar-track"
              x={x}
              y={y}
              width={w}
              height={1.7}
              fill="#0d1420"
              stroke={BANK_EDGE}
              strokeWidth={0.2}
            />
            {fanW > 0 && (
              <rect className="bank-bar-fans" x={x} y={y} width={fanW} height={1.7} fill={AIR_COLOR} />
            )}
            {restW > 0 && (
              <rect className="bank-bar-rest" x={x + fanW} y={y} width={restW} height={1.7} fill={BANK_COLOR} />
            )}
            <text x={x} y={ry(a) + 7.3} fill={BANK_COLOR} fontSize={1.3} letterSpacing={0.1}>
              illustrative draw, Dell&apos;s supply count; pale segment is fans
            </text>
            <text
              className="bank-bar-reading"
              x={rx(b) + b.w / 2}
              y={ry(b) + 5.1}
              textAnchor="middle"
              fill={BANK_COLOR}
              fontSize={1.5}
              letterSpacing={0.1}
            >
              {`${bank.label} · ${bank.shareLabel}`}
            </text>
            <text
              x={rx(b) + b.w / 2}
              y={ry(b) + 7.3}
              textAnchor="middle"
              fill={BANK_COLOR}
              fontSize={1.3}
              letterSpacing={0.1}
            >
              {bank.fanLabel}
            </text>
          </g>
        );
      })()}
      {/* Orientation: a logical map, host band above the GPU tray. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        HOST above · HGX B300 GPU TRAY below
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        GPU fabric ports are on the tray
      </text>
    </svg>
    </MapFrame>
  );
}
