import { useMemo, useState } from "react";
import type { MouseEvent } from "react";
import "./vizpalette.css";
import "./charts.css";
import { formatReading, linePath, nearestStep, resolveCharts, stackSegments, xPositions, yPercent } from "./chartLogic";
import type { ChartSpec, ConstantField, LineChart, StackChart } from "./chartLogic";
import { segmentWidths } from "../timelineScale";

const SLOTS = 6;

function percentAcross(e: MouseEvent<Element>): number {
  const box = e.currentTarget.getBoundingClientRect();
  return box.width === 0 ? 0 : ((e.clientX - box.left) / box.width) * 100;
}

function Sparkline({
  chart,
  xs,
  cursor,
  upTo,
  onCursor,
}: {
  chart: LineChart;
  xs: number[];
  cursor: number;
  upTo?: number;
  onCursor?: (step: number) => void;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const limit = upTo ?? chart.values.length - 1;
  const clampStep = (i: number) => Math.min(i, limit);
  const shown = hover ?? cursor;
  const reading = formatReading(chart.values[shown], chart.unit);
  return (
    <div className="tw-ch-line" data-field={chart.field}>
      <div className="tw-ch-head">
        <span className="tw-ch-label">{chart.label}</span>
        <span className="tw-ch-reading">
          {hover !== null && hover !== cursor ? `step ${hover + 1}: ` : ""}
          {reading}
        </span>
      </div>
      <div
        className={onCursor ? "tw-ch-plot clickable" : "tw-ch-plot"}
        role="img"
        aria-label={
          `${chart.label} over the trace: ${formatReading(chart.values[cursor], chart.unit)} on step ${cursor + 1}, ` +
          `from ${formatReading(chart.min, chart.unit)} to ${formatReading(chart.max, chart.unit)}.`
        }
        onPointerMove={(e) => setHover(clampStep(nearestStep(xs, percentAcross(e))))}
        onPointerLeave={() => setHover(null)}
        onClick={(e) => onCursor?.(clampStep(nearestStep(xs, percentAcross(e))))}
      >
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <path className="tw-ch-path" d={linePath(chart.values, xs, chart.min, chart.max, upTo)} />
          <line className="tw-ch-cursor" x1={xs[cursor]} x2={xs[cursor]} y1={0} y2={100} />
          {hover !== null && <line className="tw-ch-hover" x1={xs[hover]} x2={xs[hover]} y1={0} y2={100} />}
        </svg>
        <span
          className="tw-ch-dot"
          style={{ left: `${xs[cursor]}%`, top: `${yPercent(chart.values[cursor], chart.min, chart.max)}%` }}
        />
      </div>
    </div>
  );
}

function Stack({
  chart,
  xs,
  cursor,
  upTo,
  onCursor,
}: {
  chart: StackChart;
  xs: number[];
  cursor: number;
  upTo?: number;
  onCursor?: (step: number) => void;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const n = chart.totals.length;
  const limit = upTo ?? n - 1;
  const shown = hover ?? cursor;
  // Bars are as wide as the tightest spacing allows, with a gap between neighbours.
  const spacing = n > 1 ? Math.min(...xs.slice(1).map((x, i) => x - xs[i])) : 100;
  const width = Math.max(0.6, Math.min(8, spacing * 0.7));
  const lo = xs[0] - width / 2;
  const span = xs[n - 1] + width / 2 - lo || 1;
  const px = (x: number) => ((x - lo) / span) * 100;
  const pw = (width / span) * 100;
  const stepAt = (e: MouseEvent<Element>) => {
    const target = lo + (percentAcross(e) / 100) * span;
    return Math.min(nearestStep(xs, target), limit);
  };
  return (
    <div className="tw-ch-stack">
      <div className="tw-ch-head">
        <span className="tw-ch-label">{chart.title}</span>
        <span className="tw-ch-reading">
          {hover !== null && hover !== cursor ? `step ${hover + 1}: ` : ""}
          {formatReading(chart.totals[shown], chart.unit)}
        </span>
      </div>
      <div
        className={onCursor ? "tw-ch-plot tall clickable" : "tw-ch-plot tall"}
        role="img"
        aria-label={
          `${chart.title}, step ${cursor + 1}: ` +
          chart.parts.map((p) => `${p.label} ${formatReading(p.values[cursor], chart.unit)}`).join(", ") +
          `, total ${formatReading(chart.totals[cursor], chart.unit)}.`
        }
        onPointerMove={(e) => setHover(stepAt(e))}
        onPointerLeave={() => setHover(null)}
        onClick={(e) => onCursor?.(stepAt(e))}
      >
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {chart.totals.map((_, step) =>
            step > limit ? null : (
              <g
                key={step}
                className={step === cursor ? "tw-ch-bar current" : step === hover ? "tw-ch-bar hover" : "tw-ch-bar"}
                data-step={step}
              >
                {stackSegments(chart, step, 100).map((seg, i) =>
                  seg.height > 0 ? (
                    <rect key={i} data-slot={i % SLOTS} x={px(xs[step]) - pw / 2} width={pw} y={seg.y} height={seg.height} />
                  ) : null,
                )}
              </g>
            ),
          )}
        </svg>
      </div>
      <div className="tw-ch-legend">
        {chart.parts.map((part, i) => (
          <span key={part.field} className="tw-ch-key">
            <span className="tw-ch-swatch" data-slot={i % SLOTS} aria-hidden="true" />
            {part.label}
            <span className="tw-ch-key-value">{formatReading(part.values[shown], chart.unit)}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

function Constants({ fields }: { fields: ConstantField[] }) {
  if (fields.length === 0) return null;
  return (
    <div className="tw-ch-constants">
      The same on every step: {fields.map((f) => `${f.label} ${formatReading(f.value, f.unit)}`).join("; ")}.
    </div>
  );
}

/**
 * Small multiples for a trace: one sparkline per declared numeric field over
 * the whole trace with the cursor marked, and a stacked bar per step for a
 * group of fields declared to sum to a total.
 *
 * What is drawn comes from the twin's response (`viz.charts`), so a twin
 * adds a chart by declaring it. A field that never changes is one line of
 * text, not a flat chart. Clicking a point moves the cursor to that step.
 *
 * `costs` (one per step) offers the proportional x axis of the Timeline
 * beside the even one, because even steps hide that steps differ in length.
 * `reveal="cursor"` draws only what has played so far, for a simulator whose
 * future should not show before it runs.
 */
export function TraceCharts({
  specs,
  trace,
  cursor,
  onCursor,
  costs,
  reveal = "all",
}: {
  specs: readonly ChartSpec[] | null | undefined;
  trace: readonly object[];
  cursor: number;
  onCursor?: (step: number) => void;
  costs?: readonly number[];
  reveal?: "all" | "cursor";
}) {
  const charts = useMemo(() => resolveCharts(specs, trace), [specs, trace]);
  const [byCost, setByCost] = useState(false);
  const xs = useMemo(
    () => xPositions(trace.length, byCost && costs ? segmentWidths(costs) : null),
    [trace.length, byCost, costs],
  );
  if (charts.length === 0) return null;
  const at = Math.max(0, Math.min(trace.length - 1, cursor));
  const upTo = reveal === "cursor" ? at : undefined;
  const constants = charts.filter((c): c is ConstantField => c.kind === "constant");
  return (
    <div className="tw-viz tw-charts">
      {costs && costs.length === trace.length && (
        <div className="tw-ch-axis" role="group" aria-label="Horizontal axis">
          <button type="button" className="tw-ch-toggle" aria-pressed={!byCost} onClick={() => setByCost(false)}>
            Even steps
          </button>
          <button type="button" className="tw-ch-toggle" aria-pressed={byCost} onClick={() => setByCost(true)}>
            Width by cost
          </button>
        </div>
      )}
      {charts.map((chart, i) =>
        chart.kind === "line" ? (
          <Sparkline key={`l-${chart.field}`} chart={chart} xs={xs} cursor={at} upTo={upTo} onCursor={onCursor} />
        ) : chart.kind === "stack" ? (
          <Stack key={`s-${i}`} chart={chart} xs={xs} cursor={at} upTo={upTo} onCursor={onCursor} />
        ) : null,
      )}
      <Constants fields={constants} />
    </div>
  );
}
