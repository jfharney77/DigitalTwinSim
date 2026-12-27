// DCI-314: reading the pace table the backend serves (GET /api/pace). The
// arithmetic is backend/app/pace.py's; this file only picks a row and words
// it, so the panel stays a renderer. Tested in test/pace.test.ts.

export interface PaceRowLike {
  copySharePct: number;
  hostIopsThousands: number;
  hostSharePct: number;
  copyRateMbPerS: number;
  reducedHours: number;
  unreducedHours: number;
}

export interface PaceLike {
  capPct: number;
  windowHours: number;
  rows: PaceRowLike[];
}

// The slider cannot leave the floor's cap: shares outside 1..cap are pulled in.
export function clampShare(pace: PaceLike, share: number): number {
  const lo = pace.rows[0]?.copySharePct ?? 1;
  return Math.min(Math.max(Math.round(share), lo), pace.capPct);
}

export function rowFor(pace: PaceLike, share: number): PaceRowLike | null {
  const want = clampShare(pace, share);
  return pace.rows.find((r) => r.copySharePct === want) ?? null;
}

// 35.6 -> "35.6 hours"; 177.8 -> "7.4 days (177.8 hours)".
export function fmtHours(h: number): string {
  const hours = `${h.toLocaleString("en-US", { maximumFractionDigits: 1 })} hours`;
  if (h < 48) return hours;
  return `${(h / 24).toLocaleString("en-US", { maximumFractionDigits: 1 })} days (${hours})`;
}

export function fmtRate(mbPerS: number): string {
  return mbPerS >= 1000
    ? `${(mbPerS / 1000).toLocaleString("en-US", { maximumFractionDigits: 2 })} GB/s`
    : `${mbPerS.toLocaleString("en-US", { maximumFractionDigits: 0 })} MB/s`;
}

// How many times the trace's window the copy takes at this share.
export function timesTheWindow(pace: PaceLike, hours: number): number {
  return pace.windowHours > 0 ? hours / pace.windowHours : 0;
}
