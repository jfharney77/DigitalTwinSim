import { kindStyles } from "@twinsim/twin-ui";
import {
  hasRibbon,
  joulesAt,
  layout,
  marks,
  segments,
  summary,
  xAt,
} from "../bootRibbon";
import type { Block, BringUpState, RegionKind } from "../types";

// Where the seconds go (DCI-361): one segment per step, as wide as the step's
// seconds and as tall as its watts, under the block map and as wide as it.
// Every number is read from the served trace by ../bootRibbon; the seconds
// and watts are the twin's illustrative values and the strip says so.

const MARGIN = 2.5; // the block map's outline padding, so the two line up
const TOP = 6.2; // y of the tallest possible segment's top
const PLOT_H = 8; // drawn height of FULL_WATTS
const FULL_WATTS = 8;
const MIN_W = 1.6; // narrowest a segment is drawn, in map units

// A tie goes to the first kind here. The SoC is lit on almost every step, so
// it comes last: a step is coloured by what it adds to the SoC.
const ORDER: readonly RegionKind[] = [
  "memory", "network", "sideband", "io", "power", "security", "sensor", "soc",
];
const STYLE = kindStyles(ORDER);

const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));

export function BootRibbon({
  trace,
  cursor,
  regions,
  width,
}: {
  trace: BringUpState[];
  cursor: number;
  regions: Block[];
  width: number; // the anatomy's width, in its own units
}) {
  if (!hasRibbon(trace)) return null;
  const kindOf: Record<string, string> = {};
  for (const r of regions) kindOf[r.id] = r.kind;
  const segs = segments(trace, kindOf, ORDER);
  const boxes = layout(segs, width, MIN_W);
  const ms = marks(trace);
  const sum = summary(trace);
  const W = width + 2 * MARGIN;
  const H = 21.5;
  const base = TOP + PLOT_H;
  const full = Math.max(FULL_WATTS, ...segs.map((s) => s.height));
  const state = trace[cursor];
  const playX = MARGIN + xAt(state?.elapsedSeconds ?? 0, segs, boxes);
  const soFar = joulesAt(trace, cursor);
  const playText = state
    ? `t+${state.elapsedSeconds} s · ${state.powerWatts} W · ${fmt(soFar)} J so far`
    : "";
  const playRight = playX > W / 2;
  const update = sum.outageSeconds !== null;

  return (
    <figure className="boot-ribbon">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="group"
        aria-label={
          `Where the seconds go: ${segs.length} steps over ${sum.totalSeconds} seconds. ` +
          "Each segment is as wide as its step's seconds and as tall as its watts. " +
          "Illustrative timings and watts."
        }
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
        <line
          x1={MARGIN}
          x2={W - MARGIN}
          y1={base}
          y2={base}
          stroke="#33415a"
          strokeWidth={0.2}
        />
        {segs.map((s, i) => {
          const b = boxes[i];
          const h = (s.height / full) * PLOT_H;
          const current = s.step === cursor;
          const style = s.kind ? STYLE[s.kind as RegionKind] : undefined;
          const name =
            `${s.label}: ${s.width} s at ${s.height} W, ${s.joules} J ` +
            `(t+${s.x0} s to t+${s.x0 + s.width} s)`;
          return (
            <rect
              key={s.step}
              className={current ? "br-seg br-seg-current" : "br-seg"}
              role="img"
              aria-label={name}
              x={MARGIN + b.x + 0.12}
              y={base - h}
              width={Math.max(0.2, b.w - 0.24)}
              height={h}
              fill={style?.stroke ?? "#8494aa"}
              fillOpacity={s.step <= cursor ? 0.95 : 0.4}
              stroke={current ? "var(--accent)" : "none"}
              strokeWidth={0.45}
            >
              <title>{name}</title>
            </rect>
          );
        })}
        {ms.map((m, i) => {
          const x = MARGIN + xAt(m.seconds, segs, boxes);
          // Two rows of labels, so marks that sit close together do not
          // write over each other; each label ends at its own line.
          const y = 2.4 + 2.1 * (i % 2);
          const left = x > W * 0.3;
          return (
            <g key={m.id} className={`br-mark br-mark-${m.id}`}>
              <line
                x1={x}
                x2={x}
                y1={y - 1.3}
                y2={base + 0.9}
                stroke="#dbe4f0"
                strokeWidth={0.22}
                strokeDasharray="0.7 0.5"
              />
              <text
                x={left ? x - 0.7 : x + 0.7}
                y={y}
                textAnchor={left ? "end" : "start"}
                fill="#dbe4f0"
                fontSize={1.55}
              >
                {m.label}, {m.seconds} s
              </text>
            </g>
          );
        })}
        {state && (
          <g className="br-playhead">
            <line
              x1={playX}
              x2={playX}
              y1={TOP - 0.6}
              y2={base + 1.2}
              stroke="var(--accent)"
              strokeWidth={0.3}
            />
            <text
              className="br-playhead-text"
              x={playRight ? playX - 0.7 : playX + 0.7}
              y={base + 3}
              textAnchor={playRight ? "end" : "start"}
              fill="#dbe4f0"
              fontSize={1.55}
            >
              {playText}
            </text>
          </g>
        )}
        <text x={MARGIN} y={H - 1.5} fill="#8494aa" fontSize={1.5} letterSpacing={0.2}>
          WIDTH — seconds · HEIGHT — watts, {full} W at full height
        </text>
        <text
          x={W - MARGIN}
          y={H - 1.5}
          textAnchor="end"
          fill="#8494aa"
          fontSize={1.5}
          letterSpacing={0.2}
        >
          illustrative timings and watts
        </text>
      </svg>
      <figcaption className="mini br-caption">
        {update ? (
          <>
            Management does not answer from {ms[0].seconds} s to {ms[1].seconds}{" "}
            s: {sum.outageSeconds} s of the update's {sum.totalSeconds} s. The
            controller draws {fmt(sum.totalJoules)} J over the whole update.
          </>
        ) : (
          sum.readySeconds !== null &&
          sum.longest && (
            <>
              To ready: {sum.readySeconds} s and {fmt(sum.readyJoules ?? 0)} J,{" "}
              {sum.readyMeanWatts} W on average. The longest step,{" "}
              {sum.longest.label}, takes {sum.longest.width} s (
              {sum.longestShareOfReady}% of the time to ready).
              {sum.reachableSeconds !== null && (
                <>
                  {" "}
                  The management port has no address until{" "}
                  {sum.reachableSeconds} s, {sum.reachableShareOfReady}% of the
                  way to ready, so nothing on the network can reach the
                  controller before then.
                </>
              )}
            </>
          )
        )}{" "}
        The seconds and watts are this twin's illustrative values, plausible
        for an embedded controller and not measured on a server. The
        shortest steps are drawn a little wider than their seconds so they
        stay visible.
      </figcaption>
    </figure>
  );
}
