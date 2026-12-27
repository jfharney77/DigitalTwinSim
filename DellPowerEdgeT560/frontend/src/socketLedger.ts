// DCI-251: the AC ledger drawn on the tower map. Pure: every watt and ampere
// is read from the trace step; only the limits below are constants, and
// backend/tests/test_socket_ledger.py holds them equal to the engine's.
import type { DayState } from "./types";

export const OFFICE_VOLTS = 120;
export const CONTINUOUS_AMPS = 12;
export const BREAKER_AMPS = 15;
export const SUPPLY_RATING_W = 600;

// The width, in map units, of a cord carrying everything the circuit may
// carry continuously. Widths follow the square root of the watts, so the 6 W
// of standby still shows.
export const MAX_CORD_WIDTH = 3;
export const MAX_CORD_WATTS = CONTINUOUS_AMPS * OFFICE_VOLTS;

export type LedgerState = Pick<
  DayState,
  "supplyAWatts" | "supplyBWatts" | "wallWatts" | "wallAmps" | "circuitHeadroomAmps"
>;

export function cordWatts(s: LedgerState): number[] {
  return [s.supplyAWatts, s.supplyBWatts];
}

export function cordWidth(watts: number, max = MAX_CORD_WIDTH): number {
  if (watts <= 0) return 0;
  return max * Math.sqrt(Math.min(watts, MAX_CORD_WATTS) / MAX_CORD_WATTS);
}

export function cordWidths(s: LedgerState, max = MAX_CORD_WIDTH): number[] {
  return cordWatts(s).map((w) => cordWidth(w, max));
}

export function socketGauge(s: LedgerState) {
  return {
    amps: s.wallAmps,
    continuous: CONTINUOUS_AMPS,
    breaker: BREAKER_AMPS,
    headroom: s.circuitHeadroomAmps,
    // How much of the 0-to-breaker bar is filled.
    fill: Math.min(1, Math.max(0, s.wallAmps / BREAKER_AMPS)),
  };
}

// AC watts over the supply's rating. The rating is a DC output figure, so
// this is a drawing aid, not an efficiency or a load factor.
export function supplyShare(watts: number, rating = SUPPLY_RATING_W): number {
  return Math.min(1, Math.max(0, watts / rating));
}

// The watts that left a cord on this step because it went dead while the
// wall still feeds the server; null on every other step.
export function movedWatts(
  s: LedgerState,
  previous: LedgerState | null,
): { from: number; watts: number } | null {
  if (!previous || s.wallWatts <= 0) return null;
  const now = cordWatts(s);
  const before = cordWatts(previous);
  const from = now.findIndex((w, i) => w === 0 && before[i] > 0);
  return from < 0 ? null : { from, watts: before[from] };
}

export function ledgerText(s: LedgerState, previous: LedgerState | null): string {
  const [a, b] = cordWatts(s);
  const moved = movedWatts(s, previous);
  return (
    `Cord A ${a} W, cord B ${b} W, socket ${s.wallAmps.toFixed(2)} A of ` +
    `${CONTINUOUS_AMPS} A continuous, ${s.circuitHeadroomAmps.toFixed(2)} A to spare.` +
    (moved
      ? ` The ${moved.watts} W on cord ${moved.from === 0 ? "A" : "B"} moved to the other cord.`
      : "")
  );
}
