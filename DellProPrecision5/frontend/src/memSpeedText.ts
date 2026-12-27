import type { PassRow, SpeedPeer } from "./types";

// Wording for the speed-against-paging panel (DCI-330). Every number comes
// from the backend; these only choose the words around it.

/** "11.1% slower", "14.3% faster", or "this module". */
export function penaltyText(peer: SpeedPeer): string {
  if (peer.isThisModule) return "this module";
  const p = peer.modulePenaltyPercent;
  if (p === 0) return "the same speed";
  return `module is ${Math.abs(p).toFixed(1)}% ${p > 0 ? "slower" : "faster"}`;
}

/** Seconds, with two decimals under ten so 0.29 and 0.26 stay apart. */
export function secondsText(s: number): string {
  return `${s < 10 ? s.toFixed(2) : s.toFixed(1)} s`;
}

/** One pass: a single figure when nothing is paged, a range when it is. */
export function passText(row: PassRow): string {
  if (row.pagedGb === 0) return secondsText(row.secondsBest);
  return `${secondsText(row.secondsBest)} to ${secondsText(row.secondsLru)} (estimate)`;
}

export function timesText(row: PassRow): string {
  if (row.pagedGb === 0) {
    return row.timesSlowerBest === 1
      ? "the yardstick"
      : `${row.timesSlowerBest.toFixed(1)} times the yardstick`;
  }
  return `about ${Math.round(row.timesSlowerBest)} to ${Math.round(row.timesSlowerLru)} times longer`;
}

/** Minutes for the one-fault-at-a-time column; a dash where nothing pages. */
export function oneFaultText(row: PassRow): string {
  const s = row.secondsOneFaultAtATime;
  if (s === null) return "nothing paged";
  return `about ${(s / 60).toFixed(1)} min`;
}
