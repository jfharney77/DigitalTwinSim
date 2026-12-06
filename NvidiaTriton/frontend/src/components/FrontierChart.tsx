import { useEffect, useRef, useState } from "react";
import type { FrontierPick, FrontierPoint } from "../types";

// The frontier: GPU microseconds per request across, p99 up, one line per
// request rate, one point per queue delay. twin-ui's chart components draw a
// trace over its steps (sparklines and stacked bars), which is not this
// picture, so this one chart is local. It takes its series colours from the
// shared data palette (the .tw-viz custom properties) and everything else
// from the theme tokens. Every number drawn is a field of the API response.

const n = (x: number, digits = 0) =>
  x.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
const delayMs = (us: number) =>
  (us / 1000).toLocaleString("en-US", { maximumFractionDigits: 2 });

// Ticks at a round step, about `want` of them, covering [lo, hi].
function ticks(lo: number, hi: number, want: number): number[] {
  const raw = (hi - lo) / Math.max(1, want);
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) {
    out.push(Math.round(v * 1e6) / 1e6);
  }
  return out;
}

// A padded domain; a single value still gets a visible span.
function domain(values: number[], pad: number): [number, number] {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const span = hi - lo || Math.abs(hi) * 0.2 || 1;
  return [lo - span * pad, hi + span * pad];
}

function useWidth(): [React.RefObject<HTMLDivElement>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const read = () => setWidth(Math.max(280, Math.floor(el.clientWidth)));
    read();
    const ro = new ResizeObserver(read);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width];
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
const overlaps = (a: Box, b: Box) =>
  a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

export function FrontierChart({
  points,
  rates,
  rate,
  pick,
  targetUs,
  modelName,
}: {
  points: FrontierPoint[];
  rates: number[];
  rate: number;
  pick: FrontierPick | null;
  targetUs: number | null;
  modelName: string;
}) {
  const [wrap, width] = useWidth();
  const height = Math.round(Math.min(440, Math.max(320, width * 0.6)));
  const m = { top: 30, right: 64, bottom: 44, left: 44 };
  const pw = width - m.left - m.right;
  const ph = height - m.top - m.bottom;

  const [x0, x1] = domain(points.map((p) => p.gpuUsPerRequest), 0.06);
  const p99s = points.map((p) => p.p99Us / 1000);
  const top = Math.max(...p99s);
  // The target line is drawn when it falls near the data; far outside, the
  // readout beside the chart still gives the answer.
  const targetMs =
    targetUs !== null && targetUs / 1000 <= top * 1.5 && targetUs >= 0
      ? targetUs / 1000
      : null;
  const [y0, y1] = domain(targetMs === null ? p99s : [...p99s, targetMs], 0.1);
  const sx = (v: number) => m.left + ((v - x0) / (x1 - x0)) * pw;
  const sy = (v: number) => m.top + ph - ((v - y0) / (y1 - y0)) * ph;

  const xt = ticks(x0, x1, width < 480 ? 4 : 6).filter((v) => v >= x0 && v <= x1);
  const yt = ticks(y0, y1, 5).filter((v) => v >= y0 && v <= y1);

  const lines = rates.map((r, i) => ({
    rate: r,
    colour: `var(--viz-${(i % 6) + 1})`,
    pts: points
      .filter((p) => p.ratePerS === r)
      .sort((a, b) => a.delayUs - b.delayUs),
  }));
  const focus = lines.find((l) => l.rate === rate) ?? null;

  // Rate labels sit at the delay-0 end of each line, moved apart when the
  // ends are close (under bursts every line is one point).
  const ends = lines
    .filter((l) => l.pts.length > 0)
    .map((l) => ({ line: l, x: sx(l.pts[0].gpuUsPerRequest), y: sy(l.pts[0].p99Us / 1000) }))
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) {
    if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
  }

  // Delay labels on the selected rate. Points at one place share a label;
  // a label that would cover another is left out (the table has them all).
  const groups: { x: number; y: number; delays: number[]; picked: boolean }[] = [];
  for (const p of focus?.pts ?? []) {
    const x = sx(p.gpuUsPerRequest);
    const y = sy(p.p99Us / 1000);
    const g = groups.find((q) => Math.abs(q.x - x) < 0.5 && Math.abs(q.y - y) < 0.5);
    const picked = pick !== null && pick.delayUs === p.delayUs;
    if (g) {
      g.delays.push(p.delayUs);
      g.picked = g.picked || picked;
    } else {
      groups.push({ x, y, delays: [p.delayUs], picked });
    }
  }
  // Taken already: the rate labels, the target's label, and the selected
  // line's own points.
  const placed: Box[] = ends.map((e) => ({ x: e.x + 8, y: e.y - 8, w: 52, h: 14 }));
  if (targetMs !== null) {
    placed.push({ x: m.left + pw - 110, y: sy(targetMs) - 18, w: 110, h: 16 });
  }
  for (const g of groups) placed.push({ x: g.x - 5, y: g.y - 5, w: 10, h: 10 });
  const labels: { x: number; y: number; text: string; picked: boolean }[] = [];
  const order = [...groups].sort((a, b) => Number(b.picked) - Number(a.picked));
  for (const g of order) {
    const text =
      g.delays.length === 1
        ? `${delayMs(g.delays[0])} ms`
        : `${delayMs(g.delays[0])} to ${delayMs(g.delays[g.delays.length - 1])} ms`;
    const w = text.length * 6.6 + 4;
    const tries: Box[] = [
      { x: g.x - w / 2, y: g.y - 24, w, h: 14 },
      { x: g.x - w / 2, y: g.y + 10, w, h: 14 },
      { x: g.x - w - 10, y: g.y - 7, w, h: 14 },
    ];
    const spot = tries.find(
      (b) =>
        b.x >= 2 &&
        b.x + b.w <= width - 2 &&
        b.y >= 2 &&
        b.y + b.h <= m.top + ph &&
        !placed.some((q) => overlaps(q, b)),
    );
    if (!spot) continue;
    placed.push(spot);
    labels.push({ x: spot.x + w / 2, y: spot.y + 11, text, picked: g.picked });
  }

  const summary = focus
    ? `${modelName}, ${n(rate)} requests a second. ` +
      focus.pts
        .map(
          (p) =>
            `Delay ${n(p.delayUs)} microseconds: ${n(p.gpuUsPerRequest)} microseconds of GPU time per request, p99 ${n(p.p99Us / 1000, 2)} milliseconds.`,
        )
        .join(" ") +
      (pick ? ` Recommended delay: ${n(pick.delayUs)} microseconds.` : "")
    : modelName;

  return (
    <div className="frontier-chart tw-viz" ref={wrap}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby="frontier-chart-title frontier-chart-desc"
      >
        <title id="frontier-chart-title">
          GPU time per request against p99 latency, one line per request rate
        </title>
        <desc id="frontier-chart-desc">{summary}</desc>

        {yt.map((v) => (
          <g key={`y${v}`}>
            <line className="fc-grid" x1={m.left} x2={m.left + pw} y1={sy(v)} y2={sy(v)} />
            <text className="fc-tick" x={m.left - 6} y={sy(v) + 4} textAnchor="end">
              {n(v, v % 1 === 0 ? 0 : 1)}
            </text>
          </g>
        ))}
        {xt.map((v) => (
          <g key={`x${v}`}>
            <line className="fc-grid" x1={sx(v)} x2={sx(v)} y1={m.top} y2={m.top + ph} />
            <text className="fc-tick" x={sx(v)} y={m.top + ph + 16} textAnchor="middle">
              {n(v)}
            </text>
          </g>
        ))}
        <text className="fc-axis" x={4} y={14}>
          p99 latency (ms)
        </text>
        <text className="fc-axis" x={m.left + pw} y={height - 6} textAnchor="end">
          GPU time per request (µs)
        </text>

        {targetMs !== null && (
          <g>
            <line
              className="fc-target"
              x1={m.left}
              x2={m.left + pw}
              y1={sy(targetMs)}
              y2={sy(targetMs)}
            />
            <text className="fc-target-label" x={m.left + pw} y={sy(targetMs) - 5} textAnchor="end">
              p99 target {n(targetMs, targetMs % 1 === 0 ? 0 : 2)} ms
            </text>
          </g>
        )}

        {lines.map((l) => {
          const on = l.rate === rate;
          return (
            <g key={l.rate} className={on ? "fc-line fc-line-on" : "fc-line"}>
              <polyline
                fill="none"
                stroke={l.colour}
                points={l.pts
                  .map((p) => `${sx(p.gpuUsPerRequest)},${sy(p.p99Us / 1000)}`)
                  .join(" ")}
              />
              {l.pts.map((p) => (
                <circle
                  key={p.delayUs}
                  cx={sx(p.gpuUsPerRequest)}
                  cy={sy(p.p99Us / 1000)}
                  r={on ? 4 : 2.5}
                  fill={l.colour}
                />
              ))}
            </g>
          );
        })}

        {groups
          .filter((g) => g.picked)
          .map((g) => (
            <circle key="pick" className="fc-pick" cx={g.x} cy={g.y} r={9} fill="none" />
          ))}

        {ends.map((e) => (
          <text
            key={e.line.rate}
            className={e.line.rate === rate ? "fc-rate fc-rate-on" : "fc-rate"}
            x={e.x + 10}
            y={e.y + 4}
          >
            {n(e.line.rate)}/s
          </text>
        ))}
        {labels.map((l) => (
          <text
            key={l.text}
            className={l.picked ? "fc-delay fc-delay-pick" : "fc-delay"}
            x={l.x}
            y={l.y}
            textAnchor="middle"
          >
            {l.text}
          </text>
        ))}
      </svg>
      <p className="frontier-key">
        Each line is one request rate, labelled at its delay 0 end. Labels on
        the selected rate are the queue delay. The ring is the recommended
        delay, and the dashed line is the p99 target.
      </p>
    </div>
  );
}
