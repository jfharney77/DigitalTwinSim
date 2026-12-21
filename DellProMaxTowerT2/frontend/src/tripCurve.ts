// Pure helpers for the trip-curve chart (DCI-273): the two log scales, the
// three lines, and how a multiple is written. They draw numbers the backend
// sent (GET /api/spikes) and compute nothing about the supply.

export interface CurvePoint {
  durationMs: number;
  protectionMultiple: number | null;
  envelopeMultiple: number;
  cardAllowance: number;
}

export const CHART = { w: 560, h: 250, left: 44, right: 12, top: 10, bottom: 34 };
export const X_MIN_MS = 0.05;
export const X_MAX_MS = 1000;
export const Y_MIN = 1;
export const Y_MAX = 50;
export const X_TICKS_MS = [0.1, 1, 10, 100, 1000];
export const Y_TICKS = [1, 2, 3, 5, 10, 20, 50];

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

export function xOf(ms: number): number {
  const t = Math.log(clamp(ms, X_MIN_MS, X_MAX_MS) / X_MIN_MS) / Math.log(X_MAX_MS / X_MIN_MS);
  return CHART.left + t * (CHART.w - CHART.left - CHART.right);
}

// Values above the top of the chart sit on its top edge; below 1, on the floor.
export function yOf(multiple: number): number {
  const t = Math.log(clamp(multiple, Y_MIN, Y_MAX) / Y_MIN) / Math.log(Y_MAX / Y_MIN);
  return CHART.h - CHART.bottom - t * (CHART.h - CHART.top - CHART.bottom);
}

const pt = (ms: number, multiple: number) => `${xOf(ms).toFixed(1)},${yOf(multiple).toFixed(1)}`;

// A smooth line through the sampled points. A null multiple means "no height
// trips": it is drawn at the top of the chart.
export function linePoints(curve: CurvePoint[], pick: (p: CurvePoint) => number | null): string {
  return curve.map((p) => pt(p.durationMs, pick(p) ?? Y_MAX)).join(" ");
}

// Intel's table is four rows, so the envelope is drawn as steps with the drops
// exactly at the rows' own times: each level covers every spike up to its
// row's length, and past the last row only the rating itself is required.
export function envelopeSteps(
  columns: { durationMs: number; envelopeMultiple: number }[],
  tailMultiple: number,
): string {
  const out: string[] = [];
  let from = X_MIN_MS;
  for (const c of columns) {
    out.push(pt(from, c.envelopeMultiple), pt(c.durationMs, c.envelopeMultiple));
    from = c.durationMs;
  }
  out.push(pt(from, tailMultiple), pt(X_MAX_MS, tailMultiple));
  return out.join(" ");
}

export function formatMultiple(v: number | null | undefined): string {
  if (v === null || v === undefined) return "no limit";
  return `${v >= 10 ? v.toFixed(1) : v.toFixed(2)}×`;
}

export function formatMs(ms: number): string {
  if (ms >= 1000) return `${ms / 1000} s`;
  return `${ms} ms`;
}

// The stretch of spike lengths, on the sampled grid, over which a card using
// its whole allowance would trip the modelled protection. Null when none does.
export function tripWindow(curve: CurvePoint[]): { fromMs: number; toMs: number } | null {
  const hit = curve.filter(
    (p) => p.protectionMultiple !== null && p.cardAllowance > p.protectionMultiple,
  );
  if (hit.length === 0) return null;
  return { fromMs: hit[0].durationMs, toMs: hit[hit.length - 1].durationMs };
}

export function describeCurve(name: string, columns: { durationMs: number; protectionMultiple: number | null; cardAllowance: number }[]): string {
  const parts = columns.map(
    (c) =>
      `${formatMs(c.durationMs)}: trips above ${formatMultiple(c.protectionMultiple)}, a card may reach ${formatMultiple(c.cardAllowance)}`,
  );
  return `Largest card spike against spike length for ${name}, on logarithmic axes. ${parts.join("; ")}.`;
}
