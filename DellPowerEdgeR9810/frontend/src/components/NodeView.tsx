import type { NodeAnatomy, NodeRegion, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven server floorplan renderer: draws whatever regions the backend
// sends, so a different server is data (anatomy.py), not code — same
// principle as the GPU app's AnatomyView and the other chassis twins'
// ChassisView. The `active` set lights regions up during playback. The
// board outline and the memory-channel lines are derived from the region
// kinds: the outline is the bounding box of the processors and memory, and
// each memory bank draws a line to the nearest processor. With one
// processor every line ends in the same place, which is the lesson.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["storage", "cooling", "cpu", "memory", "riser", "network", "boot", "management", "power"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

// The kinds that sit on the main board.
const BOARD_KINDS: RegionKind[] = ["cpu", "memory"];
const BOARD_PAD = 0.9;
// Channel lines drawn per memory bank (the anatomy draws four channels each).
const LINES_PER_BANK = 4;

export function NodeView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  domains = 1,
}: {
  anatomy: NodeAnatomy;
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
  // Sub-NUMA domains to tint on the processor: 2 halves or 4 quadrants.
  domains?: number;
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
  // The board outline: one box around the processor and memory.
  const bar = anatomy.regions.filter((r) => BOARD_KINDS.includes(r.kind));
  const cpus = anatomy.regions.filter((r) => r.kind === "cpu");
  const banks = anatomy.regions.filter((r) => r.kind === "memory");
  const barBox =
    bar.length > 0
      ? {
          x0: Math.min(...bar.map((r) => r.x)),
          y0: Math.min(...bar.map((r) => r.y)),
          x1: Math.max(...bar.map((r) => r.x + r.w)),
          y1: Math.max(...bar.map((r) => r.y + r.h)),
        }
      : null;
  const boardLit = bar.some((r) => active?.has(r.id) ?? false);
  const boardLook = cpus[0] ? regionLook?.(cpus[0].id) : undefined;
  // Memory channels: from each bank to the nearest processor's near edge.
  const channels = banks.flatMap((bank) => {
    const cy = bank.y + bank.h / 2;
    const cpu = [...cpus].sort(
      (a, b) => Math.abs(a.y + a.h / 2 - cy) - Math.abs(b.y + b.h / 2 - cy),
    )[0];
    if (!cpu) return [];
    const above = cy < cpu.y + cpu.h / 2;
    const y1 = above ? bank.y + bank.h : bank.y;
    const y2 = above ? cpu.y : cpu.y + cpu.h;
    const lit = (active?.has(bank.id) ?? false) && (active?.has(cpu.id) ?? false);
    return Array.from({ length: LINES_PER_BANK }, (_, k) => {
      const t = (k + 1) / (LINES_PER_BANK + 1);
      // Fan the far banks' lines out past the near banks' so all are visible.
      const x = cpu.x + cpu.w * t;
      return { key: `${bank.id}-${k}`, x, y1, y2, lit };
    });
  });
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
      {/* The board, outlined under its parts, and the memory channels:
          every line ends at the one processor. */}
      <g
        className="board-outline"
        pointerEvents="none"
        style={boardLook ? { opacity: boardLook.opacity } : undefined}
      >
        {barBox && (
          <rect
            x={barBox.x0 + MARGIN - BOARD_PAD}
            y={barBox.y0 + MARGIN - BOARD_PAD}
            width={barBox.x1 - barBox.x0 + 2 * BOARD_PAD}
            height={barBox.y1 - barBox.y0 + 2 * BOARD_PAD}
            rx={1}
            fill="#101a2a"
            stroke={boardLit ? "var(--accent)" : "#3a4a6b"}
            strokeOpacity={boardLit ? 0.7 : 0.8}
            strokeWidth={0.22}
            strokeDasharray={boardLit ? undefined : "1 0.7"}
          />
        )}
        {channels.map((c) => (
          <line
            key={c.key}
            x1={c.x + MARGIN}
            y1={c.y1 + MARGIN}
            x2={c.x + MARGIN}
            y2={c.y2 + MARGIN}
            stroke={c.lit ? "var(--accent)" : "#4a4066"}
            strokeOpacity={c.lit ? 0.9 : 0.7}
            strokeWidth={c.lit ? 0.35 : 0.2}
          />
        ))}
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
            {r.kind === "cpu" && domains > 1 && (
              // One tinted block and a name per domain; which cores and
              // channels really form one is not published.
              <g pointerEvents="none" data-domains={domains}>
                {Array.from({ length: domains }, (_, i) => {
                  const w = r.w / 2;
                  const h = domains === 4 ? r.h / 2 : r.h;
                  const x = rx(r) + (i % 2) * w;
                  const y = ry(r) + Math.floor(i / 2) * h;
                  return (
                    <g key={i}>
                      <rect
                        x={x + 0.3}
                        y={y + 0.3}
                        width={w - 0.6}
                        height={h - 0.6}
                        rx={0.5}
                        fill={i === 0 || i === 3 ? "#000000" : "#ffffff"}
                        fillOpacity={i === 0 || i === 3 ? 0.35 : 0.08}
                      />
                      <text
                        x={x + w / 2}
                        // At the foot, clear of the processor's own label.
                        y={y + h - 1}
                        textAnchor="middle"
                        fontSize={1.5}
                        fill="#e6ecf5"
                      >
                        D{i + 1}
                      </text>
                    </g>
                  );
                })}
              </g>
            )}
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
      {/* Orientation: top-down into the chassis, front at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        FRONT — drive bay &amp; fans
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        REAR — cards between two power supplies
      </text>
    </svg>
    </MapFrame>
  );
}
