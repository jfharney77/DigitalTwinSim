import type { CloudAnatomy, CloudRegion, HostStrip, RegionKind } from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven stack renderer: draws whatever regions the backend sends, so
// a different stack is data (anatomy.py), not code — same principle as the
// other twins' ChassisView/RackView/ClusterView.
//
// Two pieces of derived drawing carry the argument, both computed from
// region kinds:
//
//   1. Unused hypervisor slots are drawn dimmed rather than hidden. The
//      empty slots are the product — an option not taken is still an
//      option — so removing them would quietly reverse the lesson.
//   2. Each pool draws its own separate line up to the hypervisor row.
//      On a hyperconverged diagram compute and storage would share one
//      connector because they are one purchase; here they visibly do not.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["controlplane", "workload", "hypervisor", "compute", "storage", "network", "fabric"];
const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions doing work at this step.
const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const POOL_KINDS: RegionKind[] = ["compute", "storage", "network"];

export function StackView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  hostStrip,
}: {
  anatomy: CloudAnatomy;
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
  // Tour mode: a camera box in the anatomy's own coordinates (the margin is
  // added here) and a per-region layer look. Without them the map draws
  // exactly as before.
  camera?: { x: number; y: number; w: number; h: number };
  regionLook?: (id: string) => { opacity: number; dx: number; dy: number };
  // The wave planner's hosts, drawn inside the compute pool at the switch.
  hostStrip?: HostStrip | null;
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
  const rx = (r: CloudRegion) => r.x + MARGIN;
  const ry = (r: CloudRegion) => r.y + MARGIN;
  const mid = (r: CloudRegion) => rx(r) + r.w / 2;

  const hypervisors = anatomy.regions.filter((r) => r.kind === "hypervisor");
  const pools = POOL_KINDS.map((k) =>
    anatomy.regions.find((r) => r.kind === k),
  ).filter(Boolean) as CloudRegion[];
  // A camera box maps to the same framing scaled down, so the whole-map box
  // reproduces the default viewBox exactly and a tween never jumps.
  const viewBox = camera
    ? `${camera.x} ${camera.y} ${camera.w + 2 * MARGIN} ${
        camera.h + (2 * MARGIN + 4) * (camera.h / anatomy.height)
      }`
    : `0 0 ${W} ${H + 4}`;
  const hvRowTop = hypervisors.length ? Math.min(...hypervisors.map(ry)) : 0;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={viewBox}
      aria-label={`${anatomy.name} stack map`}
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

      {/* Each pool rises to the hypervisor row on its own line. Three
          separate connectors, because they are three separate purchases. */}
      <g stroke="#2b3950" strokeWidth={0.25} fill="none" strokeDasharray="1.2 1.2">
        {pools.map((p) => (
          <line
            key={`lift-${p.id}`}
            x1={mid(p)}
            y1={ry(p)}
            x2={mid(p)}
            y2={hvRowTop + (hypervisors[0]?.h ?? 0)}
          />
        ))}
      </g>

      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        // An unused hypervisor slot is dimmed, never hidden: the empty
        // slots are the product.
        const dimmed = r.kind === "hypervisor" && !isActive && !!active?.size;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 3 && vSize >= 1.05;
        const fontSize = hSize;
        const look = regionLook?.(r.id);
        const baseOpacity = dimmed ? 0.42 : 1;
        const stroke = isSel || isActive ? "var(--accent)" : style.stroke;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className={isActive ? "an-region region-active" : "an-region"}
            opacity={look ? undefined : baseOpacity}
            style={
              look
                ? {
                    opacity: baseOpacity * look.opacity,
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : undefined
            }
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
            onMouseMove={(e) => onHover?.(r.id, e.clientX, e.clientY)}
            onMouseLeave={() => onHover?.(null, 0, 0)}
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
              strokeDasharray={dimmed ? "1 1" : undefined}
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
            {dimmed && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill="#8494aa"
                fontSize={1.4}
              >
                available
              </text>
            )}
          </g>
        );
      })}
      {hostStrip &&
        anatomy.regions
          .filter((r) => r.kind === "compute")
          .map((r) => <Hosts key="hosts" {...hostStrip} x={rx(r)} y={ry(r)} w={r.w} h={r.h} />)}

      {/* Orientation: what is decoupled from what. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        ONE CONTROL PLANE ↑
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        THREE POOLS, BOUGHT SEPARATELY ↓
      </text>
    </svg>
    </MapFrame>
  );
}

// One cell per server, 16 to a row, filling the compute block under its label.
// Colour and a letter both name the hypervisor, so neither has to carry it alone.
function Hosts({ old, moved, fresh, x, y, w, h }: HostStrip & {
  x: number; y: number; w: number; h: number;
}) {
  const total = old + moved + fresh;
  const cols = 16;
  const rows = Math.max(3, Math.ceil(total / cols));
  const cw = (w - 2) / cols;
  const ch = (h - 4.4) / rows;
  return (
    <g className="hoststrip" pointerEvents="none" aria-hidden="true">
      {Array.from({ length: total }, (_, i) => {
        const on = i < old ? "old" : i < old + moved ? "moved" : "fresh";
        const cx = x + 1 + (i % cols) * cw;
        const cy = y + 3.6 + Math.floor(i / cols) * ch;
        return (
          <g key={i} className={`host host-${on}`}>
            <rect x={cx + 0.12} y={cy + 0.12} width={cw - 0.24} height={ch - 0.24} rx={0.2} />
            <text x={cx + cw / 2} y={cy + ch / 2 + 0.36} textAnchor="middle" fontSize={1.05}>
              {on === "old" ? "V" : "N"}
            </text>
          </g>
        );
      })}
    </g>
  );
}
