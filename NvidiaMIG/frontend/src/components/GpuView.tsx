import type {
  GpuAnatomy,
  GpuRegion,
  InstancePhase,
  RegionKind,
} from "../types";
import { useId } from "react";
import { wallMarks, wallSentence } from "../sliceCells";
import type { SmLane } from "../sliceCells";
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

// The wall's own marks (DCI-131), on the dark diagram in both page themes.
// Exported for the legend beside the map.
export const WALL_COLOURS = {
  // Work being delivered: the compute family's text colour, so it reads as
  // the SM block's own.
  delivered: KIND_STYLE.compute.text,
  cellBack: "#0d1420",
  cellLine: "#5b6d87",
  hatch: "#aebbd0",
  ghost: "#e8eef7",
  queue: ERROR,
} as const;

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
  demandUnits,
  deliveredUnits,
  cfDeliveredUnits,
  clockFactor,
  lostUnits,
  powerShare,
}: {
  anatomy: GpuAnatomy;
  // What each instance is doing, instance 1 first; omit on pages with no trace.
  instancePhases?: InstancePhase[];
  // The work each instance is asked for, what it delivers, and what the same
  // demand would get under time-slicing, in the engine's units (100 per SM
  // slice), instance 1 first. With all three (and instancePhases) the map
  // draws the wall: slice cells, idle hatching, the queue and the
  // time-slicing outline. Without them it draws exactly as before.
  demandUnits?: number[];
  deliveredUnits?: number[];
  cfDeliveredUnits?: number[];
  // The shared-power-cap scenario only: the clock the GPU runs at, the units
  // each instance lost to it, and the GPU's draw as a share of its cap.
  clockFactor?: number;
  lostUnits?: number[];
  powerShare?: number;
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
  const hatchId = `mig-hatch-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const marks =
    instancePhases && demandUnits && deliveredUnits && cfDeliveredUnits
      ? wallMarks(
          lanes.map((l): SmLane | null => {
            const r = anatomy.regions.find((x) => x.id === `sm-i${l.idx}`);
            return r && r.smSlices > 0 ? r : null;
          }),
          lanes.map((l) => l.x + l.w),
          // Lanes are numbered from 1 with no gaps, so lane k reads entry k - 1.
          {
            phases: lanes.map((l) => instancePhases[l.idx - 1] ?? "none"),
            demand: lanes.map((l) => demandUnits[l.idx - 1] ?? 0),
            delivered: lanes.map((l) => deliveredUnits[l.idx - 1] ?? 0),
            cfDelivered: lanes.map((l) => cfDeliveredUnits[l.idx - 1] ?? 0),
            clockFactor,
            lost: lostUnits && lanes.map((l) => lostUnits[l.idx - 1] ?? 0),
          },
        )
      : null;
  const phaseOf = (idx: number): InstancePhase | undefined => instancePhases?.[idx - 1];
  const slowed = (idx: number) => (lostUnits?.[idx - 1] ?? 0) > 0;
  const lostId = `${hatchId}-lost`;
  const powerRegion =
    powerShare === undefined ? null : anatomy.regions.find((r) => r.id === "power");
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
      }${marks && marks.length > 0 ? ` Work: ${wallSentence(marks)}.` : ""}`}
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
      {/* The power strip filling to the GPU's one cap. */}
      {powerRegion && powerShare !== undefined && (
        <g pointerEvents="none" className="power-fill">
          <rect
            x={rx(powerRegion) + 0.5}
            y={ry(powerRegion) + 0.5 + (powerRegion.h - 1) * (1 - powerShare)}
            width={0.9}
            height={(powerRegion.h - 1) * powerShare}
            fill={powerShare >= 1 ? ERROR : "var(--accent)"}
          />
          <rect
            x={rx(powerRegion) + 0.3}
            y={ry(powerRegion) + 0.3}
            width={1.3}
            height={0.4}
            fill="#e8eef7"
          />
        </g>
      )}
      {/* The wall (DCI-131): what each instance's SM slices deliver, the idle
          capacity next door, the queue that stops at its own edge, and the
          same demand under time-slicing. Geometry is sliceCells.ts. */}
      {marks && (
        <g pointerEvents="none" className="slice-wall">
          <defs>
            <pattern
              id={hatchId}
              width={0.9}
              height={0.9}
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <rect width={0.9} height={0.9} fill={WALL_COLOURS.cellBack} />
              <rect width={0.28} height={0.9} fill={WALL_COLOURS.hatch} />
            </pattern>
            <pattern
              id={lostId}
              width={0.7}
              height={0.7}
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(-45)"
            >
              <rect width={0.7} height={0.7} fill={WALL_COLOURS.cellBack} />
              <rect width={0.35} height={0.7} fill={ERROR} />
            </pattern>
          </defs>
          {marks.map((m) => (
            <g key={m.idx} className="slice-lane" data-instance={m.idx}>
              {m.cells.map((c, k) => (
                <rect
                  key={`b${k}`}
                  x={c.x + MARGIN}
                  y={c.y + MARGIN}
                  width={c.w}
                  height={c.h}
                  fill={WALL_COLOURS.cellBack}
                />
              ))}
              {m.hatched.map((c, k) => (
                <rect
                  key={`h${k}`}
                  className="slice-idle"
                  x={c.x + MARGIN}
                  y={c.y + MARGIN}
                  width={c.w}
                  height={c.h}
                  fill={`url(#${hatchId})`}
                />
              ))}
              {m.filled.map((c, k) => (
                <rect
                  key={`f${k}`}
                  className="slice-fill"
                  x={c.x + MARGIN}
                  y={c.y + MARGIN}
                  width={c.w}
                  height={c.h}
                  fill={WALL_COLOURS.delivered}
                />
              ))}
              {m.lostCells.map((c, k) => (
                <rect
                  key={`l${k}`}
                  className="slice-lost"
                  x={c.x + MARGIN}
                  y={c.y + MARGIN}
                  width={c.w}
                  height={c.h}
                  fill={`url(#${lostId})`}
                />
              ))}
              {m.cells.map((c, k) => (
                <g key={`c${k}`}>
                  <rect
                    className="slice-cell"
                    x={c.x + MARGIN}
                    y={c.y + MARGIN}
                    width={c.w}
                    height={c.h}
                    fill="none"
                    stroke={m.crossed ? ERROR : WALL_COLOURS.cellLine}
                    strokeWidth={0.22}
                  />
                  {m.crossed && (
                    <path
                      className="slice-cross"
                      d={`M${c.x + MARGIN} ${c.y + MARGIN}l${c.w} ${c.h}M${c.x + MARGIN} ${
                        c.y + c.h + MARGIN
                      }l${c.w} ${-c.h}`}
                      stroke={ERROR}
                      strokeWidth={0.22}
                      fill="none"
                    />
                  )}
                </g>
              ))}
              {m.queue && (
                <g className="slice-queue">
                  <rect
                    x={m.queue.x + MARGIN}
                    y={m.queue.y + MARGIN}
                    width={m.queue.w}
                    height={m.queue.h}
                    fill={WALL_COLOURS.queue}
                  />
                  {/* Chevrons at the bar's end: the work pressing on the wall. */}
                  {[2.2, 1.3].map((back) => {
                    const cx = m.queue!.x + m.queue!.w - back + MARGIN;
                    const cy = m.queue!.y + MARGIN;
                    const h = m.queue!.h;
                    return (
                      <path
                        key={back}
                        d={`M${cx} ${cy + 0.2}l0.45 ${h / 2 - 0.2}l-0.45 ${h / 2 - 0.2}`}
                        stroke="#0d1420"
                        strokeWidth={0.22}
                        fill="none"
                      />
                    );
                  })}
                </g>
              )}
              {m.ghost &&
                (m.ghost.w > 0 ? (
                  <rect
                    className="slice-ghost"
                    x={m.ghost.x + MARGIN}
                    y={m.ghost.y + MARGIN}
                    width={m.ghost.w}
                    height={m.ghost.h}
                    fill="none"
                    stroke={WALL_COLOURS.ghost}
                    strokeWidth={0.2}
                    strokeDasharray="0.7 0.5"
                  />
                ) : (
                  // Time-slicing delivers nothing: the outline has no width
                  // left, and what remains is its left edge.
                  <rect
                    className="slice-ghost slice-ghost-zero"
                    x={m.ghost.x + MARGIN - 0.45}
                    y={m.ghost.y + MARGIN}
                    width={0.2}
                    height={m.ghost.h}
                    fill={WALL_COLOURS.ghost}
                  />
                ))}
              {m.queue && (
                <>
                  <rect
                    className="slice-wall-mark"
                    x={m.queue.wall.x + MARGIN}
                    y={m.queue.wall.y + MARGIN}
                    width={m.queue.wall.w}
                    height={m.queue.wall.h}
                    fill={ERROR}
                  />
                  <text
                    className="slice-queue-label"
                    x={m.queue.wall.x + m.queue.wall.w + MARGIN + 0.7}
                    y={m.queue.y + MARGIN + m.queue.h - 0.1}
                    fontSize={1.45}
                    letterSpacing={0.1}
                    fill={ERROR}
                    stroke="#0d1420"
                    strokeWidth={0.5}
                    strokeLinejoin="round"
                    paintOrder="stroke"
                  >
                    {m.queue.label}
                  </text>
                </>
              )}
            </g>
          ))}
        </g>
      )}
      {/* Each instance's own state, written in its own lane. */}
      {instancePhases && (
        <g pointerEvents="none" className="instance-tags">
          {lanes.map((l) => {
            const p = phaseOf(l.idx);
            if (!p) return null;
            const bad =
              p === "faulted" || p === "reset" || p === "saturated" || slowed(l.idx);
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
                {slowed(l.idx) ? "power capped" : INSTANCE_TAG[p]}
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

// The legend for the wall's marks, beside the map on the trace page.
export function WallLegend({ power = false }: { power?: boolean }) {
  const id = `mig-hatch-key-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const box = { width: 22, height: 12, viewBox: "0 0 22 12", "aria-hidden": true } as const;
  return (
    <section className="wall-legend" aria-label="Work on the map">
      <h2>Work on the map</h2>
      <ul>
        {power && (
          <li>
            <svg {...box}>
              <defs>
                <pattern id={`${id}-lost`} width={4} height={4} patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
                  <rect width={4} height={4} fill={WALL_COLOURS.cellBack} />
                  <rect width={2} height={4} fill={ERROR} />
                </pattern>
              </defs>
              <rect x={1} y={2} width={20} height={8} fill={`url(#${id}-lost)`} stroke={WALL_COLOURS.cellLine} />
            </svg>
            <span>
              <b>Lost to the power cap</b>
              <em>work the instance would have done at full clock; the strip on the power block shows the GPU's draw against its one cap</em>
            </span>
          </li>
        )}
        <li>
          <svg {...box}>
            <rect x={1} y={2} width={20} height={8} fill={WALL_COLOURS.cellBack} />
            <rect x={1} y={2} width={13} height={8} fill={WALL_COLOURS.delivered} />
            <path d="M1 2h20v8h-20zM11 2v8" fill="none" stroke={WALL_COLOURS.cellLine} />
          </svg>
          <span>
            <b>Delivered</b>
            <em>one cell per SM slice, 100 units of work each, filled to what the instance delivers</em>
          </span>
        </li>
        <li>
          <svg {...box}>
            <defs>
              <pattern id={id} width={4} height={4} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                <rect width={4} height={4} fill={WALL_COLOURS.cellBack} />
                <rect width={1.3} height={4} fill={WALL_COLOURS.hatch} />
              </pattern>
            </defs>
            <rect x={1} y={2} width={20} height={8} fill={`url(#${id})`} stroke={WALL_COLOURS.cellLine} />
          </svg>
          <span>
            <b>Idle, and it cannot be lent</b>
            <em>hatched only while another instance has work waiting</em>
          </span>
        </li>
        <li>
          <svg {...box}>
            <rect x={1} y={4} width={16} height={4} fill={WALL_COLOURS.queue} />
            <rect x={17} y={1} width={2.5} height={10} fill={WALL_COLOURS.queue} />
          </svg>
          <span>
            <b>Queued behind the wall</b>
            <em>work asked for beyond the instance's own slices; it stops at their edge</em>
          </span>
        </li>
        <li>
          <svg {...box}>
            <rect x={1} y={2} width={20} height={8} fill={WALL_COLOURS.cellBack} />
            <rect x={2} y={3} width={18} height={6} fill="none" stroke={WALL_COLOURS.ghost} strokeDasharray="3 2" />
          </svg>
          <span>
            <b>Under time-slicing</b>
            <em>what the same demand would get with no walls, on the same scale</em>
          </span>
        </li>
        <li>
          <svg {...box}>
            <rect x={1} y={2} width={20} height={8} fill={WALL_COLOURS.cellBack} />
            <path d="M1 2h20v8h-20zM1 2l20 8M1 10l20 -8" fill="none" stroke={ERROR} />
          </svg>
          <span>
            <b>Stopped</b>
            <em>a faulted or reset instance delivers nothing</em>
          </span>
        </li>
      </ul>
    </section>
  );
}
