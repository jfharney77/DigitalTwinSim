import type { CleanDay } from "./types";

// Pure drawing arithmetic for the space ledger (DCI-294): the four buckets
// stacked into areas, and the truncated axis the sawtooth is read on. No
// React and no DOM, so node --test can run it on engine output.

export const BUCKETS = ["live", "reclaimable", "held", "orphaned"] as const;
export type Bucket = (typeof BUCKETS)[number];

export function bucketTb(row: CleanDay, b: Bucket): number {
  if (b === "live") return row.liveTb;
  if (b === "reclaimable") return row.reclaimableTb;
  if (b === "held") return row.heldByLockTb;
  return row.orphanedByLockTb;
}

/** The four buckets added up: the trace's physical TB, within rounding. */
export function ledgerTotal(row: CleanDay): number {
  return row.liveTb + row.reclaimableTb + row.heldByLockTb + row.orphanedByLockTb;
}

export interface Frame {
  w: number;
  h: number;
  pad: number;
  days: number;
  yMin: number;
  yMax: number;
}

export function px(f: Frame, day: number): number {
  return f.pad + (day / Math.max(f.days, 1)) * (f.w - 2 * f.pad);
}

export function py(f: Frame, tb: number): number {
  const t = (tb - f.yMin) / Math.max(f.yMax - f.yMin, 1e-9);
  return f.h - f.pad - Math.min(1, Math.max(0, t)) * (f.h - 2 * f.pad);
}

/** One closed area per bucket, stacked in BUCKETS order from the axis up.
 *  A bucket that is empty all run gets an empty string. */
export function stackAreas(ledger: CleanDay[], f: Frame): Record<Bucket, string> {
  const out = { live: "", reclaimable: "", held: "", orphaned: "" } as Record<Bucket, string>;
  if (ledger.length < 2) return out;
  const base = ledger.map(() => 0);
  for (const b of BUCKETS) {
    const top = ledger.map((row, i) => base[i] + bucketTb(row, b));
    if (ledger.some((row) => bucketTb(row, b) > 0)) {
      const up = ledger.map((row, i) => `${px(f, row.day).toFixed(1)},${py(f, top[i]).toFixed(1)}`);
      const down = ledger
        .map((row, i) => `${px(f, row.day).toFixed(1)},${py(f, base[i]).toFixed(1)}`)
        .reverse();
      out[b] = `M${up.join(" L")} L${down.join(" L")} Z`;
    }
    for (let i = 0; i < base.length; i++) base[i] = top[i];
  }
  return out;
}

/** The axis for the zoom strip: from just under the smallest figure once the
 *  estate has filled its retention window to just over the largest, so a
 *  5% sawtooth is most of the picture. Falls back to the whole run. */
export function zoomRange(ledger: CleanDay[], settledFromDay: number): [number, number] {
  const settled = ledger.filter((r) => r.day >= settledFromDay);
  const rows = settled.length >= 2 ? settled : ledger;
  let lo = Infinity;
  let hi = 0;
  for (const r of rows) {
    const t = ledgerTotal(r);
    lo = Math.min(lo, t, r.dailyCleanTb);
    hi = Math.max(hi, t, r.dailyCleanTb);
  }
  if (!Number.isFinite(lo)) return [0, 1];
  const span = Math.max(hi - lo, hi * 0.01, 1e-6);
  return [Math.max(0, lo - 0.15 * span), hi + 0.15 * span];
}

/** Sentence for the cursor day, used as the chart's text alternative. */
export function describeDay(row: CleanDay): string {
  const parts = [`live ${row.liveTb.toFixed(2)} TB`];
  if (row.reclaimableTb > 0) parts.push(`deleted and waiting for the clean ${row.reclaimableTb.toFixed(2)} TB`);
  if (row.heldByLockTb > 0) parts.push(`held by a lock ${row.heldByLockTb.toFixed(2)} TB`);
  if (row.orphanedByLockTb > 0) parts.push(`lock ended and never deleted ${row.orphanedByLockTb.toFixed(2)} TB`);
  const clean = row.cleanRan
    ? "The clean ran today"
    : `The next clean is in ${row.nextCleanInDays} ${row.nextCleanInDays === 1 ? "day" : "days"}`;
  return `Day ${row.day}: ${parts.join(", ")}. ${clean}. The catalog lists ${row.catalogGenerations} backups and the appliance holds ${row.applianceGenerations}.`;
}
