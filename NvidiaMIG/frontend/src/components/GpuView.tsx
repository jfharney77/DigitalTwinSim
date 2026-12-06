import type {
  GpuAnatomy,
  GpuRegion,
  InstancePhase,
  RegionKind,
} from "../types";
import { MapFrame, kindActiveFills, kindStyles, useAccessibleMap, usePanZoom } from "@twinsim/twin-ui";

// Data-driven GPU map: draws whatever regions the backend sends, so a
// different GPU or layout is data (anatomy.py), not code. The `active` set
// lights regions during playback. The instance lanes are derived from the
// region ids (the `-iN` suffix), never hard-coded, and each lane carries its
// own state tag from `instancePhases`. An instance that does not exist yet is
// drawn dim; a faulted instance's lane is outlined dashed in the error
// colour; a saturated one is tagged as full.

const MARGIN = 2.5; // outline padding, in the anatomy's own units

// Colours come from the shared palette, by kind family (scripts/gen_palette.py).
const KINDS: readonly RegionKind[] = ["compute", "cache", "memory", "engine", "host", "power", "cooling", "control"];
export const KIND_STYLE = kindStyles(KINDS);

// Brighter fills for regions currently carrying activity in the trace.
export const KIND_ACTIVE_FILL = kindActiveFills(KINDS);

const INSTANCE_TAG: Record<InstancePhase, string> = {
  none: "not created",
  created: "created, idle",
  running: "running",
  saturated: "FULL, work queued",
  faulted: "FAULT",
  reset: "GPU RESET",
};

const ERROR = "#e0685a";

function instanceOf(id: string): number | null {
  const m = id.match(/-i(\d+)$/);
  return m ? Number(m[1]) : null;
}

interface Lane {
  idx: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

function lanesOf(regions: GpuRegion[]): Lane[] {
  const by = new Map<number, GpuRegion[]>();
  for (const r of regions) {
    const s = instanceOf(r.id);
    if (s === null) continue;
    by.set(s, [...(by.get(s) ?? []), r]);
  }
  return [...by.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([idx, rs]) => {
      const x0 = Math.min(...rs.map((r) => r.x));
      const y0 = Math.min(...rs.map((r) => r.y));
      const x1 = Math.max(...rs.map((r) => r.x + r.w));
      const y1 = Math.max(...rs.map((r) => r.y + r.h));
      return { idx, x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    });
}

export function GpuView({
  anatomy,
  active,
  selected,
  onSelect,
  onHover,
  camera: tourCamera,
  regionLook,
  instancePhases,
}: {
  anatomy: GpuAnatomy;
  // What each instance is doing, instance 1 first; omit on pages with no trace.
  instancePhases?: InstancePhase[];
  active?: Set<string>;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  // Client (viewport) coords, for the photo tooltip; null on leave.
  onHover?: (id: string | null, cx: number, cy: number) => void;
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
  const rx = (r: { x: number }) => r.x + MARGIN;
  const ry = (r: { y: number }) => r.y + MARGIN;
  const lanes = lanesOf(anatomy.regions);
  const phaseOf = (idx: number): InstancePhase | undefined => instancePhases?.[idx - 1];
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
      aria-label={`${anatomy.name}: logical map. Four GPU instance lanes; only the host link, power delivery and heat sink cross them.${
        instancePhases
          ? " Instances: " +
            instancePhases
              .map((p, i) => `instance ${i + 1} ${INSTANCE_TAG[p]}`)
              .join(", ") +
            "."
          : ""
      }`}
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
      {/* One band per instance, under everything: a lane is the instance's
          whole world. The shared strips sit beside the bands and span all
          of them. */}
      <g pointerEvents="none">
        {lanes.map((l) => {
          const p = phaseOf(l.idx);
          const failed = p === "faulted" || p === "reset";
          const removed = p === "none";
          return (
            <g key={l.idx} className="instance-lane">
              <rect
                x={rx(l) - 0.8}
                y={ry(l) - 0.6}
                width={l.w + 1.6}
                height={l.h + 1.2}
                rx={1}
                fill={removed ? "#0a0f18" : "#111a28"}
                stroke={failed ? ERROR : "#243246"}
                strokeWidth={failed ? 0.35 : 0.2}
                strokeDasharray={failed || removed ? "1.2 0.8" : undefined}
              />
            </g>
          );
        })}
      </g>
      {anatomy.regions.map((r) => {
        const style = KIND_STYLE[r.kind];
        const isSel = r.id === selected;
        const isActive = active?.has(r.id) ?? false;
        const look = regionLook?.(r.id);
        const idx = instanceOf(r.id);
        const sp = idx !== null ? phaseOf(idx) : undefined;
        const gone = sp === "none";
        const failed = (sp === "faulted" || sp === "reset") && !isActive;
        // Fit the label to the region: shrink to fit horizontally, fall back
        // to a rotated label for tall-narrow blocks, else tooltip only.
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
        const vSize = Math.min(1.9, r.w * 0.55, (r.h - 1.6) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.4 && hSize >= 1.05;
        const showVLabel = !showLabel && !!r.label && r.w >= 2 && vSize >= 1.05;
        const fontSize = hSize;
        const stroke = isSel || isActive ? "var(--accent)" : failed ? ERROR : style.stroke;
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
                    opacity: look.opacity * (gone ? 0.25 : 1),
                    transform: `translate(${look.dx}px, ${look.dy}px)`,
                  }
                : gone
                  ? { opacity: 0.25 }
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
              strokeDasharray={failed || gone ? "1 0.7" : undefined}
            />
            {showVLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h / 2 + vSize * 0.35}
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
      {/* Each instance's own state, written in its own lane. */}
      {instancePhases && (
        <g pointerEvents="none" className="instance-tags">
          {lanes.map((l) => {
            const p = phaseOf(l.idx);
            if (!p) return null;
            const bad = p === "faulted" || p === "reset" || p === "saturated";
            const mem = anatomy.regions.find((r) => r.id === `mem-i${l.idx}`);
            const tx = mem ? rx(mem) + mem.w / 2 : rx(l) + l.w / 2;
            return (
              <text
                key={l.idx}
                x={tx}
                y={ry(l) + l.h - 1.8}
                textAnchor="middle"
                fontSize={1.7}
                letterSpacing={0.2}
                fill={bad ? ERROR : p === "running" ? "var(--accent)" : "#7d8ea6"}
                // A dark halo under the glyphs: the tag sits on whatever the
                // lane is painted, lit or not (DCI-035).
                stroke="#0d1420"
                strokeWidth={0.5}
                strokeLinejoin="round"
                paintOrder="stroke"
              >
                {INSTANCE_TAG[p]}
              </text>
            );
          })}
        </g>
      )}
      {/* Orientation: a logical map, shared parts at the left. */}
      <text x={MARGIN} y={H + 2.6} fill="#8494aa" fontSize={1.7} letterSpacing={0.3}>
        SHARED — host link, power, heat sink
      </text>
      <text
        x={W - MARGIN}
        y={H + 2.6}
        textAnchor="end"
        fill="#8494aa"
        fontSize={1.7}
        letterSpacing={0.3}
      >
        PER INSTANCE — SMs, cache, memory, engines
      </text>
    </svg>
    </MapFrame>
  );
}
