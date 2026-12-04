/**
 * The hero counter's arithmetic and words, with no React in it, so it runs
 * under `node --test` (packages/twin-ui/test/herocounter.test.ts).
 */

/** The backend's declaration (twinkit.viz.HeroCounterSpec), as the wire carries it. */
export type HeroCounterSpec = {
  field: string;
  label: string;
  expected: number;
  unit?: string;
  meaning: string;
  counterfactualField?: string | null;
  counterfactualValue?: number | null;
  counterfactualLabel?: string;
};

export type HeroCounterData = {
  label: string;
  value: number;
  /** The value the twin exists to show. */
  expected: number;
  unit?: string;
  /** One line: what a reading other than `expected` would mean. */
  meaning: string;
  /** The same count for the design the twin argues against. */
  counterfactual?: { label: string; value: number; history?: number[] };
  /** The value on every step of the trace, in order. */
  history: number[];
  /** Which entry of `history` is the current step. */
  cursor?: number;
};

type Step = Readonly<Record<string, unknown>>;

function num(step: Step | undefined, key: string): number {
  const v = step?.[key];
  return typeof v === "number" && Number.isFinite(v) ? v : 0;
}

/** Read each declared counter off the trace. Every number comes from a step. */
export function heroCountersFromTrace(
  specs: readonly HeroCounterSpec[] | null | undefined,
  trace: readonly object[],
  cursor: number,
): HeroCounterData[] {
  if (!specs || trace.length === 0) return [];
  const steps = trace as readonly Step[];
  const at = Math.max(0, Math.min(steps.length - 1, cursor));
  return specs.map((spec) => {
    const data: HeroCounterData = {
      label: spec.label,
      value: num(steps[at], spec.field),
      expected: spec.expected,
      unit: spec.unit || undefined,
      meaning: spec.meaning,
      history: steps.map((s) => num(s, spec.field)),
      cursor: at,
    };
    if (spec.counterfactualField) {
      const key = spec.counterfactualField;
      data.counterfactual = {
        label: spec.counterfactualLabel ?? "",
        value: num(steps[at], key),
        history: steps.map((s) => num(s, key)),
      };
    } else if (typeof spec.counterfactualValue === "number") {
      data.counterfactual = { label: spec.counterfactualLabel ?? "", value: spec.counterfactualValue };
    }
    return data;
  });
}

export function isExpected(value: number, expected: number): boolean {
  return value === expected;
}

export function formatValue(value: number, unit?: string): string {
  const text = value.toLocaleString("en-US", { maximumFractionDigits: 2 });
  if (!unit) return text;
  return unit === "%" ? `${text}%` : `${text} ${unit}`;
}

/** The accessible name: the value, whether it is the expected one, and what it means. */
export function heroAccessibleName(d: HeroCounterData): string {
  const value = formatValue(d.value, d.unit);
  const expected = formatValue(d.expected, d.unit);
  const parts = isExpected(d.value, d.expected)
    ? [`${d.label}: ${value}, as expected.`, `Anything other than ${expected} would mean ${d.meaning}.`]
    : [`${d.label}: ${value}, expected ${expected}.`, `This means ${d.meaning}.`];
  if (d.counterfactual) {
    parts.push(`${d.counterfactual.label}: ${formatValue(d.counterfactual.value, d.unit)}.`);
  }
  return parts.join(" ");
}

/**
 * Sparkline geometry in a w × h box. All series share one y scale, which
 * always includes the expected value so the baseline is on the chart.
 */
export function sparkGeometry(
  series: readonly (readonly number[])[],
  expected: number,
  w: number,
  h: number,
  pad = 2,
): { paths: string[]; baselineY: number; x: (index: number) => number; y: (value: number) => number } {
  const all = series.flat().concat(expected);
  const lo = Math.min(...all);
  const hi = Math.max(...all);
  const span = hi - lo || 1;
  const n = Math.max(1, ...series.map((s) => s.length));
  const x = (i: number) => (n === 1 ? w / 2 : pad + (i / (n - 1)) * (w - 2 * pad));
  const y = (v: number) => h - pad - ((v - lo) / span) * (h - 2 * pad);
  const paths = series.map((s) =>
    s.map((v, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(2)},${y(v).toFixed(2)}`).join(" "),
  );
  return { paths, baselineY: y(expected), x, y };
}
