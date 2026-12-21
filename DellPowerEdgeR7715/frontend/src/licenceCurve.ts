// The arithmetic behind the licence curve. Pure: no React, no DOM, no fetch.
// The lines and the crossovers come from the engine; this file only reads a
// line at a licence, places it on the chart's scales and words the result.

export interface Line {
  id: string;
  model: string;
  cores: number;
  intercept: number;
  slope: number;
  onEnvelope: boolean;
}

export interface Cross {
  licencePerCoreYear: number;
  fromId: string;
  toId: string;
}

// The licence axis runs from $0, so it cannot be a plain log scale: it is
// linear below about X0 and logarithmic above.
export const X0 = 5;
export const LICENCE_MAX = 20000;
export const SLIDER_STEPS = 1000;

export function costAt(line: Line, licence: number): number {
  return line.intercept + line.slope * licence;
}

// The cheapest line at a licence. On an exact tie the flatter line wins, as
// in the engine: it is the one that is cheapest just above.
export function bestAt(lines: Line[], licence: number): Line | null {
  let best: Line | null = null;
  for (const l of lines) {
    if (best === null) {
      best = l;
      continue;
    }
    const a = costAt(l, licence);
    const b = costAt(best, licence);
    if (a < b || (a === b && l.slope < best.slope)) best = l;
  }
  return best;
}

export function xFrac(licence: number, max = LICENCE_MAX): number {
  const clamped = Math.min(Math.max(licence, 0), max);
  return Math.log10(1 + clamped / X0) / Math.log10(1 + max / X0);
}

export function licenceAtFrac(frac: number, max = LICENCE_MAX): number {
  const f = Math.min(Math.max(frac, 0), 1);
  return X0 * (Math.pow(10, f * Math.log10(1 + max / X0)) - 1);
}

// Two significant figures, so the slider lands on prices a person would say.
export function roundLicence(licence: number): number {
  if (licence <= 0) return 0;
  if (licence < 10) return Math.round(licence);
  const mag = Math.pow(10, Math.floor(Math.log10(licence)) - 1);
  return Math.round(licence / mag) * mag;
}

export function sliderToLicence(position: number, max = LICENCE_MAX): number {
  return Math.min(max, roundLicence(licenceAtFrac(position / SLIDER_STEPS, max)));
}

export function licenceToSlider(licence: number, max = LICENCE_MAX): number {
  return Math.round(xFrac(licence, max) * SLIDER_STEPS);
}

// The cost axis is logarithmic: the lines span three orders of magnitude.
export function costRange(lines: Line[], max = LICENCE_MAX): [number, number] {
  if (lines.length === 0) return [1, 10];
  const lo = Math.min(...lines.map((l) => l.intercept));
  const hi = Math.max(...lines.map((l) => costAt(l, max)));
  return [lo * 0.45, hi * 1.25];
}

export function yFrac(cost: number, range: [number, number]): number {
  const [lo, hi] = range;
  const c = Math.min(Math.max(cost, lo), hi);
  return Math.log10(c / lo) / Math.log10(hi / lo);
}

// A line is straight only on linear axes, so it is sampled along the chart.
export function samples(line: Line, from = 0, to = LICENCE_MAX, n = 40, max = LICENCE_MAX): [number, number][] {
  const a = xFrac(from, max);
  const b = xFrac(to, max);
  const out: [number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const licence = licenceAtFrac(a + ((b - a) * i) / n, max);
    out.push([licence, costAt(line, licence)]);
  }
  return out;
}

export interface Segment {
  id: string;
  model: string;
  from: number;
  to: number;
}

// The lower envelope as the engine's crossovers describe it: who is cheapest
// from which licence to which.
export function envelopeSegments(lines: Line[], crossovers: Cross[], max = LICENCE_MAX): Segment[] {
  const byId = new Map(lines.map((l) => [l.id, l]));
  const first = crossovers.length ? byId.get(crossovers[0].fromId) : bestAt(lines, 0);
  if (!first) return [];
  const out: Segment[] = [];
  let current = first;
  let from = 0;
  for (const c of crossovers) {
    if (c.licencePerCoreYear >= max) break;
    out.push({ id: current.id, model: current.model, from, to: c.licencePerCoreYear });
    const next = byId.get(c.toId);
    if (!next) return out;
    current = next;
    from = c.licencePerCoreYear;
  }
  out.push({ id: current.id, model: current.model, from, to: max });
  return out;
}

export function usd(x: number): string {
  const whole = Math.abs(x) >= 1000;
  return (
    "$" +
    x.toLocaleString("en-US", {
      minimumFractionDigits: whole ? 0 : 2,
      maximumFractionDigits: whole ? 0 : 2,
    })
  );
}

export function licenceText(licence: number): string {
  return licence === 0 ? "no licence" : `${usd(licence).replace(/\.00$/, "")} a core a year`;
}

// What a screen reader hears for the chart: the winner at the cursor and
// where the answer changes.
export function curveSummary(lines: Line[], crossovers: Cross[], licence: number, unit: string): string {
  const best = bestAt(lines, licence);
  if (!best) return "No cost lines loaded.";
  const byId = new Map(lines.map((l) => [l.id, l]));
  const changes = crossovers
    .map((c) => `${usd(c.licencePerCoreYear)} (${byId.get(c.fromId)?.model ?? c.fromId} to ${byId.get(c.toId)?.model ?? c.toId})`)
    .join(", ");
  return (
    `Cost per unit of work against the licence, one line for each of ${lines.length} processors. ` +
    `At ${licenceText(licence)} the cheapest is the ${best.cores}-core ${best.model} at ` +
    `${usd(costAt(best, licence))} per ${unit}. ` +
    (changes ? `The cheapest part changes at ${changes}.` : "The cheapest part never changes.")
  );
}
