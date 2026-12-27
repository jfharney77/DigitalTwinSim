// Pure helpers for the When SHARP pays page (DCI-358). No React, no fetch:
// test/collective.test.ts runs them under Node.

export interface SlotJob {
  id: string;
  footprint: string[];
}

const UNITS: [number, string][] = [
  [1024 ** 3, "GiB"],
  [1024 ** 2, "MiB"],
  [1024, "KiB"],
];

// 65536 -> "64 KiB"; one decimal only when it is needed.
export function bytesLabel(n: number): string {
  for (const [size, name] of UNITS) {
    if (n >= size) {
      const v = n / size;
      const text = Number.isInteger(v) ? String(v) : v.toFixed(1);
      return `${text} ${name}`;
    }
  }
  return `${n} B`;
}

// Microseconds below a millisecond, milliseconds above.
export function timeLabel(us: number): string {
  if (us < 1000) return `${us.toFixed(1)} µs`;
  return `${(us / 1000).toLocaleString("en-US", { maximumFractionDigits: 2 })} ms`;
}

export function gainLabel(speedup: number): string {
  return `${speedup >= 10 ? speedup.toFixed(0) : speedup.toFixed(1)} times`;
}

// Bar length for a gain, on a scale that starts at 1 (no gain) so that the
// 2-times mark sits at the same x for every job size.
export function barWidth(speedup: number, scaleMax: number, width: number): number {
  if (scaleMax <= 1) return 0;
  const share = (Math.min(speedup, scaleMax) - 1) / (scaleMax - 1);
  return Math.max(0, Math.round(share * width * 10) / 10);
}

// Trees in use on each switch if these jobs are given one.
export function slotsUsed(jobs: SlotJob[], chosen: string[]): Record<string, number> {
  const used: Record<string, number> = {};
  for (const job of jobs) {
    if (!chosen.includes(job.id)) continue;
    for (const s of job.footprint) used[s] = (used[s] ?? 0) + 1;
  }
  return used;
}

export function names(ids: string[]): string {
  if (ids.length === 0) return "none";
  if (ids.length === 1) return ids[0];
  return `${ids.slice(0, -1).join(", ")} and ${ids[ids.length - 1]}`;
}
