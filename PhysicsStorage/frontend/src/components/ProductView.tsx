import type { MapRegion, ProductMap, SimState } from "../types";
import { MapFrame, useAccessibleMap } from "@twinsim/twin-ui";
import { useMemo } from "react";
import {
  ceilingGhostK,
  fmtK,
  fmtTickMs,
  ghostCurve,
  kneeAxes,
  kneeCaption,
  kneeCurve,
  kneeDot,
  fmtIops,
  littleLine,
  kneeTrail,
  kneeX,
  kneeY,
} from "../kneeLayout";
import type { KneePoint, KneeTail, RhoFn } from "../kneeLayout";
import { hasAdded, p99OverMean, queueFactor } from "../tail";
import type { TailModel } from "../tail";

// Label ink: black or white, whichever contrasts more with the fill under it.
// One of the two always reaches 4.58:1 on any opaque colour, so a label stays
// readable at every point of the activity ramp (DCI-035).
function inkFor(fill: string): string {
  if (!/^#[0-9a-f]{6}$/i.test(fill)) return "#ffffff";
  const lin = (i: number) => {
    const c = parseInt(fill.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const l = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) ? "#000000" : "#ffffff";
}

// The product architecture diagram, painted by LOAD (0–100%+) rather
// than temperature: blue idle → green working → yellow busy → red
// saturated; loads past 100% (over-demand) clip into deep red.

const MARGIN = 2.5;

const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.35, "#2596be"],
  [0.6, "#7fbf5a"],
  [0.8, "#e8c33d"],
  [0.92, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function loadColor(pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

// The knee band under the legend (DCI-086): latency on a log axis against
// offered load. Its numbers come from ../kneeLayout; this file only places them.
const KNEE_TOP = 8.4;      // below the map's bottom edge, under the legend
const KNEE_HEIGHT = 25.2;
const KNEE_INK = "#d5deea";
const KNEE_PANEL = "#0d1420";
const KNEE_AMBER = "#e8c33d";

export function ProductView({
  anatomy,
  state,
  trace,
  cursor,
  level = 3,
  selected,
  onSelect,
  underlay,
  xray = "schematic",
  tail,
}: {
  anatomy: ProductMap;
  state: SimState | null;
  /** The whole run and the playback position: the knee band's axes, ghost and trail. */
  trace?: readonly SimState[];
  cursor?: number;
  /** Reading level 1 to 5; the band words its log axis plainly at 1 and 2. */
  level?: number;
  selected?: string | null;
  onSelect?: (id: string | null) => void;
  underlay?: string | null;
  xray?: "schematic" | "hybrid" | "photo";
  /** How the scenario asks for p99 (DCI-070): draws the slowest 1% as a second curve. */
  tail?: TailModel;
}) {
  // The two shapes the tail model gives the band, memoised per utilization:
  // p99 over the mean, and the mean's own queue factor when c² is below 1.
  const tailMode = tail?.mode;
  const tailScv = tail?.scv ?? 1;
  const tailFixed = tail?.fixedMultiplier ?? 1;
  const shapes = useMemo((): { tail: KneeTail; queue?: RhoFn } => {
    if (!tailMode) return { tail: 1 };
    if (tailMode === "fixed") return { tail: tailFixed };
    const memo = (f: RhoFn): RhoFn => {
      const seen = new Map<number, number>();
      return (rho) => {
        let v = seen.get(rho);
        if (v === undefined) {
          v = f(rho);
          seen.set(rho, v);
        }
        return v;
      };
    };
    return {
      tail: memo((rho) => p99OverMean(rho, tailScv)),
      queue: tailScv === 1 ? undefined : memo((rho) => queueFactor(rho, tailScv)),
    };
  }, [tailMode, tailScv, tailFixed]);
  const axes = useMemo(
    () => (trace && trace.length > 0 ? kneeAxes(trace, shapes.tail, shapes.queue) : null),
    [trace, shapes],
  );
  const showKnee = !!axes && !!state && xray !== "photo";
  const caption = kneeCaption(state, tailMode === "pk" ? tailScv : 1);
  // The band is one more entry in the map's structure: not a control, but a
  // stop whose name is the caption, so a screen reader gets the sentence.
  const regions = useMemo(
    () =>
      showKnee
        ? [
            ...anatomy.regions,
            {
              id: "knee",
              label: `Latency against demand: ${caption}`,
              x: 0,
              y: anatomy.height + KNEE_TOP,
              w: anatomy.width,
              h: KNEE_HEIGHT,
            },
          ]
        : anatomy.regions,
    [anatomy, showKnee, caption],
  );
  // The keyboard and screen-reader structure of the map (twin-ui: a11y/).
  const a11yMap = useAccessibleMap({ name: anatomy.name, regions, selected, onSelect });
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const rx = (r: MapRegion) => r.x + MARGIN;
  const ry = (r: MapRegion) => r.y + MARGIN;

  return (
    <MapFrame map={a11yMap}>
    <svg
      {...a11yMap.svgProps}
      viewBox={`0 0 ${W} ${showKnee ? H + KNEE_TOP + KNEE_HEIGHT + 0.5 : H + 10}`}
      aria-label={`${anatomy.name} load map`}
      onClick={() => onSelect?.(null)}
    >
      <rect
        x={0.5} y={0.5} width={W - 1} height={H - 1} rx={1.5}
        fill="#0d1420" stroke="#1f2935" strokeWidth={0.6}
      />
      {underlay && xray !== "schematic" && (
        <image
          href={underlay}
          x={MARGIN}
          y={MARGIN}
          width={W - 2 * MARGIN}
          height={H - 2 * MARGIN}
          preserveAspectRatio="xMidYMid slice"
          opacity={xray === "photo" ? 1 : 0.85}
        />
      )}
      {state && state.iopsDeliveredK > 0 && xray !== "photo" && (
        <line
          className="flowline"
          x1={50} y1={5} x2={50} y2={H - 6}
          stroke="#7fbf5a"
          strokeWidth={0.9}
          opacity={0.8}
          style={{ animationDuration: `${Math.max(0.4, 6 / Math.max(state.iopsDeliveredK / 200, 0.4))}s` }}
        />
      )}
      {state?.rebuilding && (
        <g stroke="#e8c33d" strokeWidth={0.6} opacity={0.8}>
          {[30, 50, 70].map((x) => (
            <line
              key={x}
              className="flowline"
              x1={x} y1={H - 20} x2={x + 12} y2={H - 8}
              style={{ animationDuration: "1.2s" }}
            />
          ))}
        </g>
      )}
      <g opacity={xray === "photo" ? 0.12 : xray === "hybrid" ? 0.6 : 1}>
      {anatomy.regions.map((r) => {
        const load = state?.regionLoad[r.id] ?? 0;
        const isSel = r.id === selected;
        const over = load > 100;
        const fill = loadColor(load);
        const ink = inkFor(fill);
        const len = r.label.length || 1;
        const hSize = Math.min(1.9, r.h * 0.42, (r.w - 1.4) / (len * 0.62));
        const showLabel = !!r.label && r.h > 3.0 && hSize >= 0.95;
        return (
          <g
            key={r.id}
            {...a11yMap.region(r.id)}
            className="an-region"
            onClick={(e) => {
              e.stopPropagation();
              onSelect?.(isSel ? null : r.id);
            }}
          >
            <rect
              x={rx(r)} y={ry(r)} width={r.w} height={r.h} rx={0.8}
              fill={fill}
              stroke={isSel ? "var(--accent)" : over ? "#ffffff" : "#0d1420"}
              strokeWidth={isSel ? 0.6 : over ? 0.5 : 0.3}
              strokeDasharray={over ? "1.2 0.8" : undefined}
            />
            {showLabel && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.4)}
                textAnchor="middle"
                fill={ink}
                fontSize={Math.max(hSize, 0.95)}
                fontWeight={600}
                letterSpacing={0.1}
              >
                {over ? `${r.label} — SATURATED` : r.label}
              </text>
            )}
            {r.w >= 20 && r.h >= 7 && state && (
              <text
                x={rx(r) + r.w / 2}
                y={ry(r) + r.h - 1.6}
                textAnchor="middle"
                fill={ink}
                fontSize={1.7}
                fontWeight={700}
              >
                {load.toFixed(0)}%
              </text>
            )}
          </g>
        );
      })}
      </g>
      <g>
        {Array.from({ length: 30 }, (_, i) => (
          <rect
            key={i}
            x={MARGIN + i * 2}
            y={H + 1.2}
            width={2}
            height={2.2}
            fill={loadColor(((i + 0.5) / 30) * 100)}
          />
        ))}
        <text x={MARGIN} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          idle
        </text>
        <text x={MARGIN + 62} y={H + 6.6} fill="#8494aa" fontSize={1.7}>
          saturated
        </text>
        <text x={W - MARGIN} y={H + 6.6} textAnchor="end" fill="#8494aa" fontSize={1.7}>
          colored by load / fill · click a block
        </text>
      </g>
      {showKnee && axes && state && (
        <g
          {...a11yMap.region("knee")}
          role="img"
          aria-pressed={undefined}
          className="knee-band"
          onClick={(e) => e.stopPropagation()}
        >
          <rect
            x={0.5} y={H + KNEE_TOP} width={W - 1} height={KNEE_HEIGHT} rx={1.5}
            fill={KNEE_PANEL} stroke="#1f2935" strokeWidth={0.6}
          />
          <g aria-hidden="true" opacity={xray === "hybrid" ? 0.6 : 1}>
            <KneeBand
              state={state}
              trace={trace ?? []}
              cursor={cursor ?? 0}
              axes={axes}
              caption={caption}
              novice={level <= 2}
              pooled={Object.keys(state.poolUtilPct).length > 0}
              tail={tail ? shapes.tail : null}
              queue={shapes.queue}
              // Under "pk" an added SRDF round trip is a mixture, not a
              // multiple of the mean: the hour's p99 is marked, no curve.
              tailCurve={!!tail && (tail.mode === "fixed" || !hasAdded(state))}
              x0={MARGIN + 9}
              x1={W - MARGIN - 1.5}
              top={H + KNEE_TOP}
            />
          </g>
        </g>
      )}
    </svg>
    </MapFrame>
  );
}

function pathOf(points: { x: number; y: number }[]): string {
  return points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(2)} ${p.y.toFixed(2)}`).join(" ");
}

function KneeBand({
  state,
  trace,
  cursor,
  axes,
  caption,
  novice,
  pooled,
  tail,
  queue,
  tailCurve,
  x0,
  x1,
  top,
}: {
  state: SimState;
  trace: readonly SimState[];
  cursor: number;
  axes: NonNullable<ReturnType<typeof kneeAxes>>;
  caption: string;
  novice: boolean;
  pooled: boolean;
  tail: KneeTail | null;
  queue?: RhoFn;
  tailCurve: boolean;
  x0: number;
  x1: number;
  top: number;
}) {
  const yTop = top + 4.4;
  const yBottom = top + 17.2;
  const X = (dK: number) => kneeX(dK, axes, x0, x1);
  const Y = (ms: number) => kneeY(ms, axes, yBottom, yTop);
  const place = (pts: KneePoint[]) => pts.map((p) => ({ x: X(p.dK), y: Y(p.ms) }));

  const curve = kneeCurve(state, axes.xMaxK, undefined, 1, queue);
  // The slowest 1%: the same curve times p99 over the mean at each load.
  const p99Curve = useMemo(
    () => (tail !== null && tailCurve ? kneeCurve(state, axes.xMaxK, undefined, tail, queue) : []),
    [state, axes, tail, tailCurve, queue],
  );
  const p99Wall = p99Curve.filter((p) => p.clamped);
  const rising = curve.filter((p, i) => !p.clamped || !curve[i - 1]?.clamped);
  const wall = curve.filter((p) => p.clamped);
  const ghost = ghostCurve(trace, state, axes.xMaxK, undefined, 1, queue);
  const dot = kneeDot(state, axes);
  // Closed loop (TI-142): the line X = N / latency, labelled below the curve.
  const little = littleLine(state, axes);
  const littleAt = little.length > 0
    ? little[Math.max(0, little.findIndex((q) => q.ms <= axes.yMinMs * 4))]
    : null;
  const closedAxis = axes.xMinK !== undefined;
  const trail = kneeTrail(trace, cursor, axes);
  const oldCeiling = ceilingGhostK(trace, cursor);
  const rebuilding = state.online && state.rebuildFactor > 1;
  const rhoPct = state.iopsCapacityK > 0 ? (100 * state.iopsDemandK) / state.iopsCapacityK : 100;
  const ink = rebuilding ? KNEE_AMBER : loadColor(rhoPct);

  const capX = X(state.iopsCapacityK);
  const oldX = oldCeiling === null ? null : X(oldCeiling);
  const wallY = wall.length > 0 ? Y(wall[0].ms) : null;
  const wallX0 = wall.length > 0 ? X(wall[0].dK) : x1;
  // Hatching under the clamped stretch: the model stops here, the array does not.
  const hatch: string[] = [];
  if (wallY !== null) {
    for (let x = wallX0 + 0.9; x <= x1; x += 0.9) {
      hatch.push(`M${x.toFixed(2)} ${wallY.toFixed(2)} l-0.9 1.1`);
    }
  }
  const halo = { paintOrder: "stroke" as const, stroke: KNEE_PANEL, strokeWidth: 0.6, strokeLinejoin: "round" as const };

  return (
    <>
      <text x={x0 - 8.5} y={top + 2.7} fill={KNEE_INK} fontSize={1.7}>
        {closedAxis
          ? novice
            ? "response time against requests finished a second · both scales are stretched"
            : "latency against throughput, both log scales"
          : novice
            ? "response time against the load the hosts ask for · each step up is 10 times slower"
            : "latency (log scale) against offered load"}
        {pooled ? " · whole system, not each pool" : ""}
      </text>
      {ghost && !novice && (
        <text x={x1} y={top + 2.7} textAnchor="end" fill={KNEE_INK} fontSize={1.5}>
          solid: now · faint: healthy
        </text>
      )}
      {/* Axes: three ticks, each 10 times the one below. */}
      {axes.ticksMs.map((ms) => (
        <g key={ms}>
          <line x1={x0} x2={x1} y1={Y(ms)} y2={Y(ms)} stroke="#1f2935" strokeWidth={0.25} />
          <text className="knee-tick" x={x0 - 0.8} y={Y(ms) + 0.55} textAnchor="end" fill={KNEE_INK} fontSize={1.5}>
            {fmtTickMs(ms)} ms
          </text>
        </g>
      ))}
      <line x1={x0} x2={x0} y1={yTop} y2={yBottom} stroke="#3a4a5e" strokeWidth={0.3} />
      <line x1={x0} x2={x1} y1={yBottom} y2={yBottom} stroke="#3a4a5e" strokeWidth={0.3} />
      {capX - x0 > 9 && (
        <text x={x0} y={top + 19.8} fill={KNEE_INK} fontSize={1.5}>
          {axes.xMinK ? fmtIops(axes.xMinK) : "0"}
        </text>
      )}
      <text x={x1} y={top + 19.8} textAnchor="end" fill={KNEE_INK} fontSize={1.5}>
        {fmtK(axes.xMaxK)} IOPS
      </text>

      {state.online && (
        <>
          {/* Where the ceiling was, for a few hours after it jumps. */}
          {oldX !== null && (
            <g className="knee-ceiling-ghost" opacity={0.5}>
              <line x1={oldX} x2={oldX} y1={yBottom - 2.4} y2={yBottom + 0.7} stroke={KNEE_INK} strokeWidth={0.3} />
            </g>
          )}
          {oldX !== null && oldCeiling !== null && Math.abs(oldX - capX) > 13 && x1 - oldX > 16 && (
            <text className="knee-ceiling-was" x={oldX} y={top + 19.8} textAnchor="middle" fill={KNEE_INK} fontSize={1.5}>
              was {fmtK(oldCeiling)}
            </text>
          )}
          <line
            className="knee-ceiling"
            x1={capX} x2={capX} y1={yTop} y2={yBottom + 0.7}
            stroke={KNEE_INK} strokeWidth={0.25} strokeDasharray="0.8 0.6"
          />
          <text className="knee-ceiling-label" x={Math.min(capX, x1 - 15)} y={top + 19.8} textAnchor="middle" fill={KNEE_INK} fontSize={1.5}>
            ceiling {fmtK(state.iopsCapacityK)}
          </text>

          {ghost && (
            <path
              className="knee-ghost"
              d={pathOf(place(ghost))}
              fill="none" stroke={KNEE_INK} strokeWidth={0.25} opacity={0.35}
            />
          )}
          {p99Curve.length > 0 && (
            <g className="knee-p99">
              <path
                d={pathOf(place(p99Curve))}
                fill="none" stroke={KNEE_INK} strokeWidth={0.3} strokeDasharray="0.5 0.5" opacity={0.85}
              />
              {p99Wall.length > 0 && (
                <text
                  className="knee-p99-label"
                  x={x1 - 0.4} y={Y(p99Wall[0].ms) + 1.75} textAnchor="end"
                  fill={KNEE_INK} fontSize={1.5} style={halo}
                >
                  {novice ? "dotted: the slowest 1%" : "dotted: p99"}
                </text>
              )}
            </g>
          )}
          <path className="knee-curve" d={pathOf(place(rising))} fill="none" stroke={ink} strokeWidth={0.5} strokeLinejoin="round" />
          {wallY !== null && (
            <g className="knee-wall">
              <path d={pathOf(place(wall))} fill="none" stroke={ink} strokeWidth={0.5} strokeDasharray="1 0.7" />
              <path d={hatch.join(" ")} fill="none" stroke={ink} strokeWidth={0.2} opacity={0.7} />
              <text
                x={x1 - 0.4} y={wallY + 3.5} textAnchor="end"
                fill={KNEE_INK} fontSize={1.5} style={halo}
              >
                {little.length > 0 ? "past 98% of the ceiling" : "clamped: the model stops here"}
              </text>
            </g>
          )}
          {rebuilding && (
            <text className="knee-rebuild" x={x0 + 1.2} y={yTop + 1.6} fill={KNEE_AMBER} fontSize={1.5} style={halo}>
              × {state.rebuildFactor} while rebuilding
            </text>
          )}

          {littleAt && (
            <g className="knee-little">
              <path
                d={pathOf(place(little))}
                fill="none" stroke={KNEE_AMBER} strokeWidth={0.35} strokeDasharray="1.6 0.7"
              />
              <text
                x={X(littleAt.dK) + 1} y={Y(littleAt.ms)} fill={KNEE_AMBER} fontSize={1.5} style={halo}
              >
                {Math.round(state.littlesN ?? 0)} in flight ÷ latency
              </text>
            </g>
          )}

          {trail.map((d) => (
            <circle
              key={d.tH}
              className="knee-trail"
              cx={X(d.dK)} cy={Y(d.ms)} r={0.5}
              fill={KNEE_INK}
              opacity={0.1 + 0.45 * (1 - d.age / 13)}
            />
          ))}
          {dot && tail !== null && (
            <circle
              className="knee-p99-dot"
              cx={X(dot.dK)} cy={Y(state.p99Ms)} r={0.6}
              fill={KNEE_PANEL} stroke={KNEE_INK} strokeWidth={0.3}
            />
          )}
          {dot && (
            <g className="knee-dot">
              {dot.saturated && (
                <circle
                  cx={X(dot.dK)} cy={Y(dot.ms)} r={1.7}
                  fill="none" stroke="#ffffff" strokeWidth={0.3} strokeDasharray="0.7 0.5"
                />
              )}
              <circle cx={X(dot.dK)} cy={Y(dot.ms)} r={0.95} fill="#ffffff" stroke={ink} strokeWidth={0.35} />
            </g>
          )}
        </>
      )}
      <text className="knee-caption" x={x0 - 8.5} y={top + 23.4} fill={KNEE_INK} fontSize={1.9}>
        {caption}
      </text>
    </>
  );
}
