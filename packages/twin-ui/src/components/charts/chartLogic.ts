/**
 * TraceCharts' arithmetic, with no React in it, so it runs under
 * `node --test` (packages/twin-ui/test/charts.test.ts).
 */

/** The backend's declaration (twinkit.viz.ChartSpec), as the wire carries it. */
export type ChartSpec = {
  fields: string[];
  kind: "line" | "stack";
  unit?: string;
  title?: string;
  labels?: string[];
  /** For a stack: the step field its parts sum to. */
  total?: string | null;
};

export type LineChart = { kind: "line"; field: string; label: string; unit: string; values: number[]; min: number; max: number };
export type ConstantField = { kind: "constant"; field: string; label: string; unit: string; value: number };
export type StackChart = {
  kind: "stack";
  title: string;
  unit: string;
  parts: { field: string; label: string; values: number[] }[];
  /** The declared total on every step (the field named by `total`). */
  totals: number[];
  max: number;
};
export type ResolvedChart = LineChart | ConstantField | StackChart;

type Step = Readonly<Record<string, unknown>>;

export function seriesOf(trace: readonly object[], field: string): number[] {
  return (trace as readonly Step[]).map((step) => {
    const v = step[field];
    return typeof v === "number" && Number.isFinite(v) ? v : 0;
  });
}

export function isConstant(values: readonly number[]): boolean {
  return values.every((v) => v === values[0]);
}

/** camelCase to words: `busbarAmps` reads "busbar amps". */
export function fieldLabel(field: string): string {
  return field.replace(/([a-z0-9])([A-Z])/g, "$1 $2").toLowerCase();
}

/**
 * Turn the declaration into what is drawn. A `line` chart gives one
 * sparkline per field, except that a field holding one value on every step
 * is not a chart: it collapses to a line of text.
 */
export function resolveCharts(specs: readonly ChartSpec[] | null | undefined, trace: readonly object[]): ResolvedChart[] {
  if (!specs || trace.length === 0) return [];
  const out: ResolvedChart[] = [];
  for (const spec of specs) {
    const unit = spec.unit ?? "";
    const label = (i: number) => spec.labels?.[i] ?? fieldLabel(spec.fields[i]);
    if (spec.kind === "stack") {
      const parts = spec.fields.map((field, i) => ({ field, label: label(i), values: seriesOf(trace, field) }));
      const totals = spec.total ? seriesOf(trace, spec.total) : stackSums(parts.map((p) => p.values));
      out.push({ kind: "stack", title: spec.title ?? "", unit, parts, totals, max: Math.max(0, ...totals) });
      continue;
    }
    spec.fields.forEach((field, i) => {
      const values = seriesOf(trace, field);
      if (isConstant(values)) out.push({ kind: "constant", field, label: label(i), unit, value: values[0] });
      else out.push({ kind: "line", field, label: label(i), unit, values, min: Math.min(...values), max: Math.max(...values) });
    });
  }
  return out;
}

export function stackSums(parts: readonly (readonly number[])[]): number[] {
  const n = parts[0]?.length ?? 0;
  return Array.from({ length: n }, (_, i) => parts.reduce((sum, p) => sum + p[i], 0));
}

/**
 * One step's stacked bar: a segment per part, bottom up, in a box `height`
 * tall whose full height is `max`. Segment heights sum to the bar's height.
 */
export function stackSegments(
  chart: StackChart,
  step: number,
  height: number,
): { label: string; value: number; y: number; height: number }[] {
  const scale = chart.max > 0 ? height / chart.max : 0;
  let top = height;
  return chart.parts.map((part) => {
    const value = part.values[step] ?? 0;
    const h = value * scale;
    top -= h;
    return { label: part.label, value, y: top, height: h };
  });
}

/** Where each step sits across a width of 100: evenly, or at the centre of its timeline segment. */
export function xPositions(count: number, segmentPercents?: readonly number[] | null): number[] {
  if (segmentPercents && segmentPercents.length === count) {
    let left = 0;
    return segmentPercents.map((w) => {
      const centre = left + w / 2;
      left += w;
      return centre;
    });
  }
  if (count === 1) return [50];
  return Array.from({ length: count }, (_, i) => (i / (count - 1)) * 100);
}

/** A value's height in a 0–100 box, top down, with the range padded so the line never touches an edge. */
export function yPercent(value: number, min: number, max: number, pad = 12): number {
  const span = max - min || 1;
  return 100 - pad - ((value - min) / span) * (100 - 2 * pad);
}

export function linePath(values: readonly number[], xs: readonly number[], min: number, max: number, upTo?: number): string {
  const last = Math.min(values.length - 1, upTo ?? values.length - 1);
  let d = "";
  for (let i = 0; i <= last; i++) d += `${i === 0 ? "M" : "L"}${xs[i].toFixed(2)},${yPercent(values[i], min, max).toFixed(2)} `;
  return d.trim();
}

/** The step whose x is nearest a point `percent` across the chart. */
export function nearestStep(xs: readonly number[], percent: number): number {
  let best = 0;
  for (let i = 1; i < xs.length; i++) if (Math.abs(xs[i] - percent) < Math.abs(xs[best] - percent)) best = i;
  return best;
}

export function formatReading(value: number, unit?: string): string {
  const text = value.toLocaleString("en-US", { maximumFractionDigits: 2 });
  if (!unit) return text;
  return unit === "%" ? `${text}%` : `${text} ${unit}`;
}
