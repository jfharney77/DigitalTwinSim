// The silent-wrong-answer strip, as plain numbers: the lane seen from above,
// time across and sideways distance down. The limits come from the trace's
// response; only the curve between steps is drawn here, a t^2 / 2 as in
// backend/app/wrongoutput.py. Pure, so it is tested under Node.

export const DRIFT_SPAN_MS = 1000;
export const DRIFT_SPAN_MM = 1000;

export function driftMm(ms: number, accelMmS2: number): number {
  return Math.floor((accelMmS2 * ms * ms) / 2_000_000);
}

// Points (ms, mm) along the parabola from the first wrong command to `toMs`,
// stopping at the bottom of the strip.
export function driftCurve(
  toMs: number,
  accelMmS2: number,
  samples = 24,
): [number, number][] {
  const end = Math.min(toMs, DRIFT_SPAN_MS);
  return Array.from({ length: samples + 1 }, (_, i) => {
    const ms = (end * i) / samples;
    return [ms, Math.min(driftMm(ms, accelMmS2), DRIFT_SPAN_MM)];
  });
}
