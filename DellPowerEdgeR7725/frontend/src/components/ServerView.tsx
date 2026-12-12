import type { ServerAnatomy, ServerRegion, RegionKind, ThermalBlock } from "../types";
import type { FanPolicy } from "./ThermalPanel";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven block-map renderer: draws whatever regions the backend sends,
// so the server is data (anatomy.py), not code — same principle as the other
// twins' map views. The `active` set lights regions during playback, and
// `cxlBusy` draws the path from the processors across the CXL link to the
// memory modules, derived from region kinds, whenever the trace says pages
// are being read from or migrated to CXL memory.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["numanode", "dimm", "cpu", "cxllink", "cxlmemory", "riser", "storage", "boot", "network", "management", "cooling", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

function centre(r: ServerRegion) {
  return { x: r.x + r.w / 2 + MARGIN, y: r.y + r.h / 2 + MARGIN };
}

export function ServerView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  cxlBusy,
  thermal,
  policy,
}: {
  anatomy: ServerAnatomy;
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
  // True while pages are read from, or migrated to, CXL memory.
  cxlBusy?: boolean;
  // The drive-heat scenarios' block for this step, and the fan policy shown.
  thermal?: ThermalBlock | null;
  policy?: FanPolicy;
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
  const rx = (r: ServerRegion) => r.x + MARGIN;
  const ry = (r: ServerRegion) => r.y + MARGIN;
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
      aria-label={`${anatomy.name} block map`}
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
        const stroke = isSel
          ? "var(--accent)"
          : isActive
            ? "var(--accent)"
            : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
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
                y={ry(r) + (r.h < 6 ? r.h / 2 + fontSize * 0.35 : 2.6)}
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
      })}
      {cxlBusy && cxlPath(anatomy)}
      {thermal && airflow(anatomy, thermal, policy ?? "coolDrives")}
      {/* Orientation: what the OS sees on top, where the memory sits to the right. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        TOP — the NUMA nodes the OS sees
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        RIGHT — the riser slots, past the CXL link
      </text>
    </svg>
    </MapFrame>
  );
}

// The path to memory outside the DIMM slots: from each processor, across
// the CXL link, into the cards. Derived from region kinds, so a redrawn
// map keeps the path. Dashed: this is the slower way to memory.
function cxlPath(anatomy: ServerAnatomy) {
  const link = anatomy.regions.find((r) => r.kind === "cxllink");
  const mem = anatomy.regions.find((r) => r.kind === "cxlmemory");
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  if (!link || !mem || cpus.length === 0) return null;
  const b = centre(link);
  const c = centre(mem);
  return (
    <g className="load-path" pointerEvents="none">
      {cpus.map((cpu, i) => {
        const a = centre(cpu);
        // Stagger the lanes so two processors' paths do not overlap, and
        // keep them below the label at the top of the block.
        const y = a.y + cpu.h * (0.05 + 0.2 * i);
        return (
          <path
            key={cpu.id}
            d={`M ${a.x} ${y} L ${b.x} ${y} L ${b.x} ${c.y} L ${c.x} ${c.y}`}
            fill="none"
            stroke="var(--accent)"
            strokeWidth={0.6}
            strokeDasharray="1.4 1"
          />
        );
      })}
    </g>
  );
}

// Air from the drive bays, through the fans, into both processors, with the
// temperatures it produces and which part's limit set the fan speed.
function airflow(anatomy: ServerAnatomy, thermal: ThermalBlock, policy: FanPolicy) {
  const drives = anatomy.regions.find((r) => r.kind === "storage");
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  if (!drives || cpus.length === 0) return null;
  const p = thermal[policy];
  const top = drives.y + MARGIN;
  const lane = top - 0.9; // between the drives and the fan row
  const air = "#8fd0f0";
  return (
    <g pointerEvents="none">
      {cpus.map((cpu, i) => {
        const x = i === 0 ? centre(drives).x : centre(cpu).x;
        const from = centre(drives).x;
        const end = cpu.y + cpu.h + MARGIN;
        return (
          <g key={cpu.id}>
            <path
              d={`M ${from} ${top} L ${from} ${lane} L ${x} ${lane} L ${x} ${end + 0.8}`}
              fill="none"
              stroke={air}
              strokeWidth={0.6}
            />
            <path d={`M ${x - 1} ${end + 1.4} L ${x} ${end} L ${x + 1} ${end + 1.4} Z`} fill={air} />
            <text x={x + 1.6} y={end + 1.6} fill={air} fontSize={1.4}>
              {`inlet +${p.preheatKelvin.toFixed(1)} K · ${p.cpuTempC.toFixed(0)} °C`}
            </text>
          </g>
        );
      })}
      <text x={centre(drives).x} y={top + drives.h - 1.4} textAnchor="middle" fill={air} fontSize={1.4}>
        {`${p.driveWatts.toFixed(1)} W · ${p.driveTempC.toFixed(0)} °C`}
      </text>
      <text x={drives.x + MARGIN} y={top + drives.h + 2.1} fill={air} fontSize={1.7}>
        {`${p.binds === "drives" ? "Drives" : "Processors"} set the fans: ${p.airflowCfm.toFixed(0)} CFM, ${p.fanWatts.toFixed(0)} W${p.throttled ? " · drives throttled" : ""}`}
      </text>
    </g>
  );
}
