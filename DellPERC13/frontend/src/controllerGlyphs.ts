import type { EnergyBudget, WriteState } from "./types";

// DCI-116: the arithmetic behind the three things ControllerView draws from a
// trace step. No React and no DOM here, so `npm test` (node --test) can run it
// against the trace saved from the engine (test/fixtures/write.json).
//
// Every number comes from the response: nothing here is a constant of the
// controller. The joules and write counts are the twin's illustrative figures
// (README, "Sourced, illustrative, unpublished"); Dell does not publish the
// pack's capacity.

/** The pack gauge, every length a fraction of the new pack's capacity (0..1). */
export interface PackGauge {
  /** What the pack holds now. */
  fill: number;
  /** The line write-back waits for (the arming threshold). */
  arm: number;
  /** What one save of the full cache costs. */
  saveLow: number;
  /** An aged pack's ceiling (illustrative). */
  aged: number;
  /** What the save in progress has drawn so far; 0 outside the save. */
  spent: number;
  armed: boolean;
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));

export function packGauge(s: WriteState, b: EnergyBudget): PackGauge {
  const full = b.packNewJoules;
  if (!(full > 0)) {
    return { fill: 0, arm: 0, saveLow: 0, aged: 0, spent: 0, armed: s.packArmed };
  }
  const fill = clamp01(s.packJoules / full);
  return {
    fill,
    arm: clamp01(b.armThresholdJoules / full),
    saveLow: clamp01(b.saveJoules / full),
    aged: clamp01(b.packAgedJoules / full),
    // The save starts from a full pack (the trace cuts power at 800 J), so
    // what is missing from the top during `save` is what the save has spent.
    spent: s.phase === "save" ? clamp01(1 - fill) : 0,
    armed: s.packArmed,
  };
}

export type LedgerKey = "drives" | "cache" | "flash" | "lost";

export interface LedgerSeg {
  key: LedgerKey;
  x0: number;
  x1: number;
  count: number;
}

/**
 * The acknowledged writes as four end-to-end segments on a bar `width` long
 * at `maxAcked` writes. Always four, in the order drives, cache, flash, lost;
 * an empty bucket is a zero-length segment, so the caller can still draw the
 * "lost 0" tick where the lost segment would begin.
 */
export function ledgerSegments(s: WriteState, maxAcked: number, width: number): LedgerSeg[] {
  const scale = maxAcked > 0 ? width / maxAcked : 0;
  const counts: [LedgerKey, number][] = [
    ["drives", s.writesOnDrives],
    ["cache", s.writesInCache],
    ["flash", s.writesInFlash],
    ["lost", s.acknowledgedWritesLost],
  ];
  const out: LedgerSeg[] = [];
  let run = 0;
  for (const [key, count] of counts) {
    const x0 = run * scale;
    run += Math.max(0, count);
    out.push({ key, x0, x1: run * scale, count });
  }
  return out;
}

/** The largest `writesAcknowledged` in a trace: the ledger bar's fixed scale. */
export function maxAcknowledged(trace: readonly WriteState[]): number {
  return trace.reduce((m, s) => Math.max(m, s.writesAcknowledged), 0);
}

/**
 * How much of the cache-to-flash connector the save has covered, 0..1:
 * `savePercent` during the save, the whole connector while the finished image
 * sits in flash (dark, deadcard, restore), nothing on any other phase.
 */
export function saveStroke(s: WriteState): number {
  if (s.phase === "save") return clamp01(s.savePercent / 100);
  if (s.phase === "dark" || s.phase === "restore" || s.phase === "deadcard") return 1;
  return 0;
}

/**
 * What to write on the drives in the card-replaced scenario: the stripes the
 * cut interrupted are unverified until the consistency check has run.
 */
export function parityNote(s: WriteState): string | null {
  if (s.phase === "replace" || s.phase === "import") return "parity may disagree";
  if (s.phase === "check") return "parity agrees again";
  return null;
}

/** Whole joules, as the gauge prints them. */
export function joules(j: number): string {
  return `${Math.round(j)} J`;
}

/** A write count with thousands separators, the same in every locale. */
export function count(n: number): string {
  return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}
