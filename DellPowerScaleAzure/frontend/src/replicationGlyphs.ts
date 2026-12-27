// DCI-280: the arithmetic behind the four marks HybridView draws for the
// replication: the pipe in the WAN link, the seed gauge beside the Azure
// namespace, the 24-hour ring and the lock. Pure: a trace step and the
// response's arithmetic block in, numbers out. Nothing here is a new figure;
// every value is read from the trace or divided out of the arithmetic block.
// Tests: frontend/test/replicationGlyphs.test.ts (`npm test`).
import type { Arithmetic, ExtendState } from "./types";

type Step = Pick<
  ExtendState,
  "linkGbps" | "transferredTb" | "replicatedPercent" | "targetWritable" | "namespaces"
> & { phase: string };
type Sums = Pick<
  Arithmetic,
  | "datasetTb"
  | "dailyChangePercent"
  | "linkGbps"
  | "effectiveGbps"
  | "fullSyncHours"
  | "incrementalMinutes"
>;

const DAY_MINUTES = 1440;
const round = (v: number, places: number) => Number(v.toFixed(places));

// The pipe's full width is the circuit (10 Gb/s). While a sync runs the fill
// is the share SyncIQ gets (8 of 10) and the rest is drawn hatched; with the
// link idle both are zero.
export function pipeFill(
  s: Step,
  a: Sums,
): { usedFrac: number; spareFrac: number; usedGbps: number; spareGbps: number } {
  if (s.linkGbps <= 0 || a.linkGbps <= 0) {
    return { usedFrac: 0, spareFrac: 0, usedGbps: 0, spareGbps: 0 };
  }
  const used = Math.min(s.linkGbps, a.linkGbps);
  return {
    usedFrac: round(used / a.linkGbps, 4),
    spareFrac: round((a.linkGbps - used) / a.linkGbps, 4),
    usedGbps: used,
    spareGbps: round(a.linkGbps - used, 2),
  };
}

// The seed gauge: how much of the dataset has reached Azure, capped at the
// dataset so the nightly changes sent later do not overfill it. `hours` is
// the time the seed has taken at the replication rate (frac x the full
// sync), which is also the hours since the policy was paired on this trace.
export function seedFill(
  s: Step,
  a: Sums,
): { frac: number; hours: number; shownTb: number; overflowTb: number } {
  if (a.datasetTb <= 0) return { frac: 0, hours: 0, shownTb: 0, overflowTb: 0 };
  const shown = Math.min(Math.max(s.transferredTb, 0), a.datasetTb);
  const frac = shown / a.datasetTb;
  return {
    frac: round(frac, 4),
    hours: round(frac * a.fullSyncHours, 2),
    shownTb: round(shown, 2),
    overflowTb: round(Math.max(s.transferredTb - a.datasetTb, 0), 2),
  };
}

// One night's change, in TB (108 x 2 % = 2.16).
export function nightlyTb(a: Sums): number {
  return round((a.datasetTb * a.dailyChangePercent) / 100, 2);
}

// The 24-hour ring: the seed and one night's sync at the same scale. The
// seed is 1,800 minutes, one lap and a quarter; the night's sync is 36
// minutes, 2.5 % of a lap (9 degrees).
export function ringArcs(a: Sums): {
  seedTurns: number;
  slugFrac: number;
  slugDegrees: number;
  seedMinutes: number;
  slugMinutes: number;
} {
  const seedMinutes = a.fullSyncHours * 60;
  return {
    seedTurns: round(seedMinutes / DAY_MINUTES, 4),
    slugFrac: round(a.incrementalMinutes / DAY_MINUTES, 4),
    slugDegrees: round((a.incrementalMinutes / DAY_MINUTES) * 360, 2),
    seedMinutes,
    slugMinutes: a.incrementalMinutes,
  };
}

// The ring is drawn once the seed is done and the nightly syncs have begun.
export function ringShown(s: Step): boolean {
  return ["incremental", "attach", "steady"].includes(s.phase);
}

// The gauge is drawn once Azure has a namespace to fill.
export function gaugeShown(s: Step): boolean {
  return s.namespaces > 0;
}

// The lock is drawn while the Azure copy holds data and cannot be written:
// the same rule the "Azure copy" counter uses for "read-only".
export function lockShown(s: Step): boolean {
  return !s.targetWritable && s.replicatedPercent > 0;
}

// An arc of `turns` laps (clockwise from 12 o'clock, starting `startTurns`
// laps in) as an SVG path. A full lap is two half arcs, because one arc
// cannot start and end on the same point.
export function arcPath(
  cx: number,
  cy: number,
  r: number,
  startTurns: number,
  turns: number,
): string {
  const at = (t: number) => {
    const ang = 2 * Math.PI * t;
    return `${round(cx + r * Math.sin(ang), 3)} ${round(cy - r * Math.cos(ang), 3)}`;
  };
  const span = Math.min(Math.max(turns, 0), 1);
  if (span === 0) return "";
  if (span >= 1) {
    return `M ${at(startTurns)} A ${r} ${r} 0 1 1 ${at(startTurns + 0.5)} A ${r} ${r} 0 1 1 ${at(startTurns + 1)}`;
  }
  return `M ${at(startTurns)} A ${r} ${r} 0 ${span > 0.5 ? 1 : 0} 1 ${at(startTurns + span)}`;
}

// "15 h", "7.5 h": hours without a trailing ".0".
export function hoursLabel(hours: number): string {
  return `${Number(hours.toFixed(1))} h`;
}

// What a screen reader is told about the marks at this step.
export function glyphSummary(s: Step, a: Sums): string {
  const parts: string[] = [];
  const pipe = pipeFill(s, a);
  parts.push(
    pipe.usedGbps > 0
      ? `The WAN link carries ${pipe.usedGbps} of ${a.linkGbps} Gb/s; ${pipe.spareGbps} Gb/s is left for everything else.`
      : `The ${a.linkGbps} Gb/s WAN link is idle.`,
  );
  if (gaugeShown(s)) {
    const seed = seedFill(s, a);
    parts.push(
      `First copy: ${seed.shownTb} of ${a.datasetTb} TB in Azure` +
        (seed.frac > 0 ? ` after ${hoursLabel(seed.hours)}.` : "."),
    );
  }
  if (ringShown(s)) {
    const ring = ringArcs(a);
    parts.push(
      `On a 24-hour ring the nightly sync is ${ring.slugMinutes} minutes (${nightlyTb(a)} TB) and the first copy was ${ring.seedTurns} laps.`,
    );
  }
  if (lockShown(s)) parts.push("The Azure copy is read-only.");
  return parts.join(" ");
}
