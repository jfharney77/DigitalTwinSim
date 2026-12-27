// DCI-300: geometry and wording for the restart strip. Pure, so it is tested
// under node (test/restartStrip.test.ts) against test/fixtures/restart.json,
// which backend/tests/test_restart.py keeps current.
//
// One row per phase breaker: the largest group of supplies switched on in one
// instant, as amps of inrush, against the breaker's instant trip. The axis is
// linear and ends a little past the larger of the two, so a bar that crosses
// the trip line visibly crosses it.
import type { Restart, RestartBreaker } from "./types";

export interface RestartRow {
  key: string; // "A" or "B·A" with two PDUs
  label: string;
  barW: number;
  peakAmps: number;
  over: boolean; // above the instant trip: it opens
  tripped: boolean; // it did open in this run
  note: string;
}

export interface RestartStrip {
  rows: RestartRow[];
  tripX: number; // the instant trip
  planX: number; // the planner's line: trip / margin
  axisMaxA: number;
}

export function axisMax(r: Restart): number {
  const worst = Math.max(0, ...r.breakers.map((b) => b.worstPeakA));
  return Math.max(worst, r.magneticAmps) * 1.15;
}

export function restartStrip(r: Restart, width: number): RestartStrip {
  const max = axisMax(r);
  const x = (a: number) => (width * Math.min(a, max)) / max;
  const twoPdus = r.breakers.some((b) => b.feed === "B");
  return {
    rows: r.breakers.map((b) => ({
      key: `${b.feed}${b.phase}`,
      label: twoPdus ? `PDU ${b.feed} phase ${b.phase}` : `phase ${b.phase}`,
      barW: x(b.worstPeakA),
      peakAmps: b.worstPeakA,
      over: b.worstPeakA > r.magneticAmps,
      tripped: b.tripped,
      note: rowNote(b),
    })),
    tripX: x(r.magneticAmps),
    planX: x(r.magneticAmps / r.margin),
    axisMaxA: max,
  };
}

export function rowNote(b: RestartBreaker): string {
  const together =
    b.supplies === 1
      ? "1 supply"
      : b.worstGroup === b.supplies
        ? `all ${b.supplies} supplies together`
        : `${b.worstGroup} of ${b.supplies} together`;
  return `${together}: ${Math.round(b.worstPeakA)} A`;
}

// The schedule as groups: "+0 s: Switch 1, Storage 1".
export function groups(r: Restart): { delayS: number; labels: string[] }[] {
  const by = new Map<number, string[]>();
  for (const o of r.outlets) {
    by.set(o.delayS, [...(by.get(o.delayS) ?? []), o.label]);
  }
  return [...by.entries()]
    .sort((a, b) => a[0] - b[0])
    .map(([delayS, labels]) => ({ delayS, labels }));
}

export function perWindow(r: Restart): number {
  return Math.min(...r.breakers.map((b) => b.perWindow));
}

export function verdict(r: Restart): string {
  const over = r.breakers.filter((b) => b.worstPeakA > r.magneticAmps);
  const trip = Math.round(r.magneticAmps);
  if (over.length > 0) {
    const names = over.map((b) => `phase ${b.phase}`).join(" and ");
    const happened = r.restoredAtS != null;
    return (
      `${names} ${happened ? "opened" : "would open"} on the restore: its ` +
      `supplies charging together can draw more than the ${trip} A instant ` +
      `trip. Stagger the outlets and no group reaches it.`
    );
  }
  if (r.restoreS > 0) {
    return (
      `No group reaches the ${trip} A instant trip. The last outlet ` +
      `switches on ${r.restoreS} s after power returns.`
    );
  }
  return `Every outlet switches on together and no phase reaches the ${trip} A instant trip.`;
}

export function describe(r: Restart): string {
  const rows = r.breakers
    .map(
      (b) =>
        `${b.feed === "B" ? "PDU B " : ""}phase ${b.phase}: ${rowNote(b)}` +
        (b.worstPeakA > r.magneticAmps ? ", over the trip" : ""),
    )
    .join("; ");
  return (
    `Inrush at the restore against the ${Math.round(r.magneticAmps)} A instant ` +
    `trip. ${rows}. ${verdict(r)}`
  );
}
