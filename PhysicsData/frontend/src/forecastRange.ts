// DCI-085: what the console says about its own days-to-full forecast, as
// plain data.
//
// The engine emits the week-long fit (the headline), a 24 h check fit, the
// range between them when they disagree, a status and the hours it took to
// notice a planted rate change. This module turns one frame of that into the
// words and the bar the forecast tile and the map's forecast block draw.
//
// It is pure: no DOM, no React, no clock. test/forecastRange.test.ts checks
// it against frames saved from the engine's days-to-full scenario.

import type { ForecastStatus, SimState } from "./types";

/** The engine's "no rising trend" value, in days. */
export const NO_TREND_DAYS = 999;

// Axis ends the bar may take, in days. A layout choice, not physics: the
// smallest one that leaves room to the right of the range.
export const AXIS_STEPS = [5, 10, 20, 30, 45, 60, 90, 120, 180, 365, 730, 1000] as const;
const AXIS_ROOM = 1.1;

export interface ForecastReadout {
  status: ForecastStatus;
  /** False when the headline is the no-trend value: there is nothing to draw. */
  finite: boolean;
  /** True only when the two fits disagree and a range is reported. */
  hasRange: boolean;
  headlineDays: number;
  checkDays: number;
  lowDays: number;
  highDays: number;
  /** The headline as the tile prints it. */
  headline: string;
  /** The status in words, one line. */
  words: string;
  /** The short form the map's forecast block has room for. */
  compact: string;
  compactStatus: string;
  /** Extra line shown only after a capacity change. */
  note: string | null;
  /** Right end of the bar, days. */
  axisMax: number;
  /** Positions along the bar, 0 to 1. */
  lowFrac: number;
  highFrac: number;
  headFrac: number;
  checkFrac: number;
  /** Hours from a planted rate change to the console saying so; null before it has. */
  detectH: number | null;
}

type ForecastFrame = Pick<
  SimState,
  | "daysToFullForecast"
  | "daysToFullCheck"
  | "daysToFullLow"
  | "daysToFullHigh"
  | "forecastStatus"
  | "rateChangeDetectH"
>;

export function axisFor(highDays: number): number {
  const want = highDays * AXIS_ROOM;
  return AXIS_STEPS.find((s) => s >= want) ?? AXIS_STEPS[AXIS_STEPS.length - 1];
}

const d1 = (v: number) => v.toFixed(1);

export function forecastReadout(s: ForecastFrame): ForecastReadout {
  const status = s.forecastStatus;
  const head = s.daysToFullForecast;
  const finite = head < NO_TREND_DAYS;
  const hasRange = status === "rate-changed" && s.daysToFullHigh > s.daysToFullLow;
  const axisMax = axisFor(finite ? s.daysToFullHigh : 0);
  const frac = (v: number) => (finite ? Math.max(0, Math.min(1, v / axisMax)) : 0);

  let words: string;
  let compactStatus: string;
  if (!finite) {
    words = "no rising trend in the window";
    compactStatus = status === "rebaselined" ? "fit restarted" : "no trend";
  } else if (hasRange) {
    words = `the fill rate changed: ${d1(s.daysToFullLow)} to ${d1(s.daysToFullHigh)} days`;
    compactStatus = "fill rate changed";
  } else if (status === "rebaselined") {
    words = "one fit since the capacity change";
    compactStatus = "fit restarted";
  } else {
    words = "steady: the 24 h and 168 h fits agree";
    compactStatus = "steady";
  }

  return {
    status,
    finite,
    hasRange,
    headlineDays: head,
    checkDays: s.daysToFullCheck,
    lowDays: s.daysToFullLow,
    highDays: s.daysToFullHigh,
    headline: finite ? `${d1(head)} days` : "not filling",
    words,
    compact: !finite
      ? "not filling"
      : hasRange
        ? `${d1(s.daysToFullLow)} to ${d1(s.daysToFullHigh)} d`
        : `${d1(head)} d`,
    compactStatus,
    note: status === "rebaselined" ? "capacity changed: fit restarted" : null,
    axisMax,
    lowFrac: frac(s.daysToFullLow),
    highFrac: frac(s.daysToFullHigh),
    headFrac: frac(head),
    checkFrac: frac(s.daysToFullCheck),
    detectH: s.rateChangeDetectH > 0 ? s.rateChangeDetectH : null,
  };
}
