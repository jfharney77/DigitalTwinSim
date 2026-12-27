// DCI-375: time remaining two ways. Pure, and the same arithmetic as
// backend/app/estimate.py; test/estimate.test.ts holds this file to the
// backend's own answers (GET /api/estimate), saved as a fixture.
//
// "Now" is the charge left over the draw right now, which the trace already
// carries as hoursRemaining. "Typical" divides the same charge by an
// exponentially weighted average of the draw. Over a stretch of d seconds at
// a constant P watts, with averaging time tau:
//
//   avg <- avg * exp(-d / tau) + P * (1 - exp(-d / tau))
//
// seeded with the first stretch's draw. tau = 0 keeps no memory.

export interface Stretch {
  systemWatts: number;
  durationSeconds: number;
  batteryWhRemaining: number;
}

// The averaging time shown beside the instantaneous figure, in minutes.
export const TYPICAL_TAU_MIN = 30;

/** The averaged draw at the end of each stretch, in watts. */
export function ewmaDraws(steps: readonly Stretch[], tauMin: number): number[] {
  const tau = tauMin * 60;
  const out: number[] = [];
  let avg: number | null = null;
  for (const s of steps) {
    if (avg === null || tau <= 0) {
      avg = s.systemWatts;
    } else {
      const keep = Math.exp(-s.durationSeconds / tau);
      avg = avg * keep + s.systemWatts * (1 - keep);
    }
    out.push(avg);
  }
  return out;
}

/** Charge over draw in hours, or null when nothing is drawn. */
export function hoursAt(remainingWh: number, drawW: number): number | null {
  return drawW > 0 ? Math.max(remainingWh, 0) / drawW : null;
}

/** Hours left at the end of each stretch on the averaged draw. */
export function typicalHours(steps: readonly Stretch[], tauMin: number): (number | null)[] {
  return ewmaDraws(steps, tauMin).map((w, i) => hoursAt(steps[i].batteryWhRemaining, w));
}

/** Hours below two days, days from there up: a standby figure in hours is
 * not a number anyone plans with. */
export function fmtRuntime(hours: number | null): string {
  if (hours === null) return "—";
  return hours >= 48 ? `${(hours / 24).toFixed(1)} days` : `${hours.toFixed(1)} h`;
}

/** The steps the comparison draws: the day, without the night. */
export function daySteps<T extends { phase: string }>(trace: readonly T[]): T[] {
  return trace.filter((s) => s.phase !== "standby");
}
