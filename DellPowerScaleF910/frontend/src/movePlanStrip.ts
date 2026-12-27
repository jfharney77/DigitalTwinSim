// Pure geometry and wording for the move planner's chart: one cell an hour,
// coloured by impact level, and the readers' 99th-percentile latency as a
// line against the target. Every figure comes from /api/move-plan.

import type { MoveHour, MovePlan } from "./types";

export const CHART_W = 100;
export const STRIP_Y = 4;
export const STRIP_H = 7;
export const PLOT_Y = 15;
export const PLOT_H = 22;
export const CHART_H = 44;

export interface HourCell {
  x: number;
  w: number;
  level: string;
  over: boolean;
  // Share of the cell the job ran for (the finishing hour is part-filled).
  share: number;
  title: string;
}

export interface Tick {
  x: number;
  label: string;
}

const two = (n: number) => String(n).padStart(2, "0");
export const clock = (hour: number) => `${two(((hour % 24) + 24) % 24)}:00`;

const LEVEL_WORD: Record<string, string> = {
  LOW: "LOW",
  MEDIUM: "MEDIUM",
  HIGH: "HIGH",
  PAUSED: "paused",
  DONE: "done",
};

const IDLE_WORD: Record<string, string> = {
  clients: "no level keeps the target",
  rebuild: "drive rebuild",
  window: "outside the window",
  done: "move finished",
};

export function hourTitle(h: MoveHour): string {
  const head = `${clock(h.hour)}, client load ${Math.round(h.clientLoad * 100)}%`;
  if (h.phi === 0) {
    return `${head}: ${LEVEL_WORD[h.level] ?? h.level}` +
      (h.idleReason ? ` (${IDLE_WORD[h.idleReason] ?? h.idleReason})` : "");
  }
  const p99 = h.p99Ms === null ? "no steady state" : `p99 ${h.p99Ms} ms`;
  return `${head}: ${h.level}, ${h.tbThisHour} TB moved, ${p99}` +
    (h.overTarget ? ", over the target" : "");
}

/** One cell per hour of the plan, across the chart's width. */
export function hourCells(plan: Pick<MovePlan, "hours">, fullHourTb: (phi: number) => number): HourCell[] {
  const n = plan.hours.length || 1;
  const w = CHART_W / n;
  return plan.hours.map((h, i) => {
    const full = fullHourTb(h.phi);
    return {
      x: i * w,
      w,
      level: h.level,
      over: h.overTarget,
      share: h.phi > 0 && full > 0 ? Math.min(1, h.tbThisHour / full) : h.phi > 0 ? 1 : 0,
      title: hourTitle(h),
    };
  });
}

/** Top of the latency scale: a round number above the target and the worst
 *  hour, so the target line is never at the very top. */
export function latencyCeiling(plan: Pick<MovePlan, "hours">, targetMs: number): number {
  const worst = Math.max(targetMs, ...plan.hours.map((h) => h.p99Ms ?? 0));
  const padded = worst * 1.15;
  const step = padded <= 10 ? 2 : padded <= 30 ? 5 : 10;
  return Math.ceil(padded / step) * step;
}

export const latencyY = (ms: number, ceiling: number) =>
  PLOT_Y + PLOT_H - (Math.min(ms, ceiling) / ceiling) * PLOT_H;

/** The p99 line as horizontal runs, one per hour the job ran; hours with no
 *  job (and saturated hours, which have no percentile) break the line. */
export function latencySegments(
  plan: Pick<MovePlan, "hours">,
  ceiling: number,
): { x1: number; x2: number; y: number; over: boolean }[] {
  const n = plan.hours.length || 1;
  const w = CHART_W / n;
  return plan.hours.flatMap((h, i) =>
    h.phi > 0 && h.p99Ms !== null
      ? [{ x1: i * w, x2: (i + 1) * w, y: latencyY(h.p99Ms, ceiling), over: h.overTarget }]
      : [],
  );
}

/** Where the move ends on the x axis, or null for a plan that never ends. */
export function finishX(plan: Pick<MovePlan, "hours" | "totalH">): number | null {
  if (plan.totalH === null) return null;
  return (plan.totalH / (plan.hours.length || 1)) * CHART_W;
}

/** Clock labels under the chart: every 2 hours for a day, wider beyond. */
export function hourTicks(plan: Pick<MovePlan, "hours">): Tick[] {
  const n = plan.hours.length;
  const every = n <= 26 ? 2 : n <= 50 ? 4 : 6;
  const w = CHART_W / (n || 1);
  return plan.hours
    .filter((h) => h.index % every === 0)
    .map((h) => ({ x: h.index * w, label: two(h.hour) }));
}

/** One sentence a screen reader gets for the whole chart. */
export function chartSummary(plan: MovePlan, targetMs: number): string {
  const runs: string[] = [];
  let start = 0;
  for (let i = 1; i <= plan.hours.length; i++) {
    if (i === plan.hours.length || plan.hours[i].level !== plan.hours[start].level) {
      const a = plan.hours[start];
      const end = plan.hours[i - 1];
      runs.push(
        `${LEVEL_WORD[a.level] ?? a.level} from ${clock(a.hour)} to ${clock(end.hour + 1)}`,
      );
      start = i;
    }
  }
  const end = plan.finished
    ? `The move ends at ${plan.finishesAt}, ${plan.totalH} hours after it starts.`
    : "The move does not finish.";
  const latency = plan.saturated
    ? "Some hours overload the bottleneck."
    : plan.worstP99Ms === null
      ? ""
      : `Worst 99th-percentile read ${plan.worstP99Ms} ms against a target of ${targetMs} ms.`;
  return `${plan.title}. ${runs.join("; ")}. ${end} ${latency} Estimates.`.replace(/\s+/g, " ").trim();
}

/** "04:56 the next day", for the plan table. */
export function finishText(plan: Pick<MovePlan, "finished" | "finishesAt" | "finishDay">): string {
  if (!plan.finished || plan.finishesAt === null) return "does not finish";
  const day =
    plan.finishDay === 0 ? "the same day" : plan.finishDay === 1 ? "the next day" : `day ${(plan.finishDay ?? 0) + 1}`;
  return `${plan.finishesAt}, ${day}`;
}
