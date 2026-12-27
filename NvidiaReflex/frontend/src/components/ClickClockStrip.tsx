import { useId } from "react";
import { axisMax, gapBar, laneBars, laneEnd, sumGhost, type GapBar } from "../clockStrip";
import type { ModeRow } from "../types";

// The click's two timelines on one clock (DCI-211), 100 units wide under the
// map. Only bars wide enough carry a name; the sidebar's timeline table names
// every stage and is the text a screen reader gets.

const WIDTH = 100;
const PAD = 1.5;
const BAR_H = 5;
// A 0.5 ms sliver is 1.2 units on a 41 ms scale: the hatch is drawn at least
// this wide, over an outline of the sliver's true width.
const MIN_HATCH = 1.6;
const NAMES: Record<string, string> = { sample: "sample", render: "render" };

const fixed = (n: number) => n.toFixed(1);
const short = (n: number) => (Number.isInteger(n) ? `${n}` : n.toFixed(1));

function laneName(row: ModeRow): string {
  if (row.id === "ceiling-off") return "Reflex off, V-SYNC on";
  if (row.id === "ceiling-reflex") return "Reflex with its cap";
  if (row.id === "ceiling-vsync-off") return "V-SYNC off, tears";
  if (row.mode === "off") return "Reflex off";
  if (row.mode === "driver-ultra") return "Driver setting only";
  return "Reflex on";
}

// What the gap says. The driver setting's 6 ms gap is too narrow for "back
// pressure" on one line.
function gapLines(gap: GapBar, width: number): string[] {
  const { backPressureMs: blocked, queueMs: queue } = gap;
  const parts = [
    blocked > 0 ? `${short(blocked)} back pressure` : "",
    queue > 0 ? `${short(queue)} queue` : "",
  ].filter(Boolean);
  if (width >= 30 || parts.length > 1) return [parts.join(" + ")];
  return [`${short(blocked)} back`, "pressure"];
}

export function ClickClockStrip({
  lanes,
  extra,
  rows,
  reached,
}: {
  lanes: [ModeRow, ModeRow];
  extra?: ModeRow;
  rows: ModeRow[];
  reached: ReadonlySet<string>;
}) {
  const id = useId();
  const [top, off] = lanes;
  const max = axisMax(rows);
  const x = (ms: number) => PAD + (ms / max) * (WIDTH - 2 * PAD);
  const saved = Math.round((laneEnd(off) - laneEnd(top)) * 100) / 100;
  const sleep = top.pacerSleepMs;
  const sample = top.spansMs.find((s) => s.stage === "sample");
  // Room for the third lane, when there is one.
  const more = extra ? 18 : 0;

  const lane = (row: ModeRow, y: number) => {
    const gap = gapBar(row, reached);
    const end = laneEnd(row);
    const sum = sumGhost(row);
    return (
      <g data-lane={row.id}>
        <text className="cs-title" x={PAD} y={y - 1.2}>
          {laneName(row)}
        </text>
        <text className="cs-end" x={x(end)} y={y - 1.2} textAnchor="end">
          {fixed(end)} ms
        </text>
        {laneBars(row, reached).map((b) => (
          <g key={b.stage}>
            <rect
              className={b.reached ? "cs-bar" : "cs-bar cs-todo"}
              x={x(b.start)}
              y={y}
              width={x(b.end) - x(b.start)}
              height={BAR_H}
            >
              <title>{`${b.stage}: from ${short(b.start)} ms to ${short(b.end)} ms`}</title>
            </rect>
            {NAMES[b.stage] && (
              <text
                className={b.reached ? "cs-on-bar" : "cs-label"}
                x={(x(b.start) + x(b.end)) / 2}
                y={y + BAR_H / 2 + 0.7}
                textAnchor="middle"
              >
                {NAMES[b.stage]}
              </text>
            )}
          </g>
        ))}
        {laneBars(row, reached)
          .filter((b) => b.overlapMs > 0)
          .map((b) => (
            <g key={`o-${b.stage}`} data-overlap={b.overlapMs}>
              <rect
                fill={`url(#${id}-hatch)`}
                x={x(b.start)}
                y={y}
                width={Math.max(MIN_HATCH, x(b.start + b.overlapMs) - x(b.start))}
                height={BAR_H}
              >
                <title>{`${short(b.overlapMs)} ms: two stages at once`}</title>
              </rect>
              <rect
                className="cs-true"
                x={x(b.start)}
                y={y}
                width={x(b.start + b.overlapMs) - x(b.start)}
                height={BAR_H}
              />
            </g>
          ))}
        {gap && (
          <g data-gap="">
            <rect
              className={gap.reached ? "cs-gap" : "cs-gap cs-gap-todo"}
              x={x(gap.start)}
              y={y}
              width={x(gap.end) - x(gap.start)}
              height={BAR_H}
            />
            <text className="cs-label" textAnchor="middle">
              {gapLines(gap, x(gap.end) - x(gap.start)).map((line, i, lines) => (
                <tspan
                  key={line}
                  x={(x(gap.start) + x(gap.end)) / 2}
                  y={y + (lines.length > 1 ? 2.2 + 2.1 * i : 3.2)}
                >
                  {line}
                </tspan>
              ))}
            </text>
          </g>
        )}
        <line className="cs-marker" x1={x(end)} x2={x(end)} y1={y - 1} y2={y + BAR_H + 1} />
        <rect className="cs-ghost" data-sum={sum} x={x(0)} y={y + BAR_H + 1} width={x(sum) - x(0)} height={2.8} />
        <text className="cs-label" x={PAD + 1} y={y + BAR_H + 3.1}>
          stages added: {short(sum)} ms
        </text>
      </g>
    );
  };

  return (
    <figure className="clock-strip">
      <h3>The click on one clock</h3>
      <svg viewBox={`0 0 100 ${49 + more}`} role="img" aria-labelledby={`${id}-t ${id}-d`}>
        <title id={`${id}-t`}>The click on one clock</title>
        <desc id={`${id}-d`}>
          {laneName(top)} ends {fixed(laneEnd(top))} ms after the click; Reflex off ends{" "}
          {fixed(laneEnd(off))} ms after it. Stage times added would give {short(sumGhost(top))}{" "}
          and {short(sumGhost(off))} ms.
          {extra ? ` ${laneName(extra)} ends ${fixed(laneEnd(extra))} ms after the click.` : ""}
        </desc>
        <defs>
          <pattern id={`${id}-hatch`} width="1.2" height="1.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect className="cs-hatch-ground" width="1.2" height="1.2" />
            <line className="cs-hatch-line" x1="0" y1="0" x2="0" y2="1.2" />
          </pattern>
        </defs>
        {sleep > 0 && sample && (
          <g data-sleep={sleep}>
            <text className="cs-label" x={PAD} y={2.4}>
              {short(sleep)} ms Reflex sleep happens before this
            </text>
            <path
              className="cs-chevron"
              d={`M ${x(sample.startMs) - 0.9} 3.2 L ${x(sample.startMs) + 0.9} 3.2 L ${x(sample.startMs)} 4.6 Z`}
            />
          </g>
        )}
        {lane(top, 8)}
        {saved > 0 && (
          <g data-saved={saved}>
            <path
              className="cs-brace"
              d={`M ${x(laneEnd(top))} 18.6 v 1.2 H ${x(laneEnd(off))} v -1.2`}
            />
            <text className="cs-end" x={(x(laneEnd(top)) + x(laneEnd(off))) / 2} y={22.4} textAnchor="middle">
              {short(saved)} ms saved
            </text>
          </g>
        )}
        {lane(off, 28)}
        {extra && lane(extra, 46)}
        <line className="cs-axis" x1={x(0)} x2={x(max)} y1={40 + more} y2={40 + more} />
        {Array.from({ length: Math.floor(max / 5) + 1 }, (_, i) => i * 5).map((t) => (
          <g key={t}>
            <line className="cs-axis" x1={x(t)} x2={x(t)} y1={40 + more} y2={41 + more} />
            <text className="cs-tick" x={x(t)} y={43.8 + more} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        <text className="cs-tick" x={WIDTH / 2} y={47.6 + more} textAnchor="middle">
          ms since the click
        </text>
      </svg>
      <figcaption className="mini">
        Hatched: two stages at once. Outlined: the frame waiting. Dashed: the
        stage times added, which is not the latency. Grey: not reached yet.
        The overlap amounts and stage times are illustrative.
      </figcaption>
    </figure>
  );
}
