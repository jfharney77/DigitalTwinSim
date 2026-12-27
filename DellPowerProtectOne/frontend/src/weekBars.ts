// DCI-373: the arithmetic and the sentences of the week panel. Pure: every
// number is the backend's /api/week answer, and test/weekBars.test.ts checks
// these helpers against a saved copy of it.
import type { WeekNight, WeekPlan, WeekResponse } from "./types.ts";

export const fmtH = (h: number) => `${h.toFixed(2)} h`;
export const fmtGb = (gb: number) => `${Math.round(gb).toLocaleString("en-US")} GB`;

export function pickPlan(data: WeekResponse, mode: string, schedule: string): WeekPlan {
  const plan = data.plans.find((p) => p.mode === mode && p.schedule === schedule);
  if (!plan) throw new Error(`no plan ${mode}/${schedule}`);
  return plan;
}

/** The right-hand end of the hours axis: a whole hour past the longest night
 *  of any plan and past the window, so the bars keep one scale as the reader
 *  switches plans. */
export function axisHours(data: WeekResponse): number {
  const longest = Math.max(data.windowH, ...data.plans.map((p) => p.busiestH));
  return Math.floor(longest) + 1;
}

export interface BarRow {
  night: number;
  name: string;
  // Fractions of the axis, 0 to 1.
  makespan: number;
  work: number;
  job: number;
  overWindow: boolean;
  label: string;
}

export function limiterText(n: WeekNight): string {
  const l = n.limiter;
  const what = l.what === "slice" ? "a slice of" : l.what === "incremental" ? "the incremental of" : "the full of";
  return `${what} ${l.kindLabel} ${l.assetId} (${fmtGb(l.sizeGb)})`;
}

/** What sets one night's length, in words. */
export function nightLabel(n: WeekNight, streams: number): string {
  if (n.binding === "longest-job") {
    return `${fmtH(n.makespanH)}, set by ${limiterText(n)}`;
  }
  return `${fmtH(n.makespanH)}, set by the work: ${n.jobs} jobs on ${streams} streams`;
}

export function barRows(plan: WeekPlan, axisH: number, streams: number): BarRow[] {
  return plan.nights.map((n) => ({
    night: n.night,
    name: n.name,
    makespan: n.makespanH / axisH,
    work: Math.min(n.workBoundH, n.makespanH) / axisH,
    job: n.jobBoundH / axisH,
    overWindow: n.overWindowH > 0,
    label: nightLabel(n, streams),
  }));
}

/** The reading above the bars. */
export function planVerdict(plan: WeekPlan, windowH: number): string {
  const busiest = plan.nights[plan.busiestNight];
  const parts = [`Busiest night ${fmtH(plan.busiestH)}, on ${busiest.name}; quietest ${fmtH(plan.quietestH)}.`];
  if (plan.atFloor) {
    const l = plan.floorLimiter;
    parts.push(
      `That is the floor: ${l.kindLabel} ${l.assetId} (${fmtGb(l.sizeGb)}) takes ${fmtH(l.jobH)} on one stream, ` +
        "so no placement of these jobs makes the busiest night shorter.",
    );
  } else {
    parts.push(`That is ${fmtH(plan.gapH)} over the floor of ${fmtH(plan.floorH)}.`);
  }
  const over = busiest.overWindowH;
  parts.push(
    over > 0
      ? `It runs ${fmtH(over)} past the ${windowH} h window.`
      : `Every night fits the ${windowH} h window.`,
  );
  return parts.join(" ");
}

/** One row of the three-schedule table. */
export function scheduleResult(plan: WeekPlan): string {
  if (plan.atFloor) return "At the floor";
  return `${fmtH(plan.gapH)} over the floor`;
}

export function barsSummary(plan: WeekPlan, streams: number): string {
  return plan.nights.map((n) => `${n.name} ${nightLabel(n, streams)}`).join(". ") + ".";
}

/** The most any night's schedule is over its own lower bound, in hours. */
export function worstNightGap(data: WeekResponse): number {
  return Math.max(...data.plans.flatMap((p) => p.nights.map((n) => n.gapH)));
}
