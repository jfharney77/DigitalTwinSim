// DCI-378: the "When to upgrade" panel as plain numbers and sentences. Pure,
// so it is tested under Node (test/planMarks.test.ts) on a fixture saved from
// the backend; UpgradePlanPanel only draws what these return.
import type { PlanResponse, UpgradePlan } from "./types";

export function hourLabel(hour: number): string {
  return `${String(hour).padStart(2, "0")}:00`;
}

// Two significant figures below 10, whole numbers above; never "0" for a
// cost that is small and not nothing.
export function fmtCost(x: number): string {
  if (x === 0) return "0";
  if (x >= 100) return Math.round(x).toLocaleString("en-US");
  if (x >= 10) return x.toFixed(1);
  return Number(x.toPrecision(2)).toString();
}

export function fmtSeconds(s: number): string {
  return `${Math.round(s)} s`;
}

export function fmtPercent(p: number): string {
  const pct = 100 * p;
  if (pct >= 10) return `${Math.round(pct)}%`;
  if (pct >= 0.1) return `${pct.toFixed(1)}%`;
  if (pct >= 0.001) return `${Number(pct.toPrecision(1))}%`;
  return "under 0.001%";
}

export function fmtTimes(x: number): string {
  return x >= 1000 ? `${Number(x.toPrecision(2)).toLocaleString("en-US")} times` : `${Math.round(x)} times`;
}

export interface Bar {
  hour: number;
  x: number;
  w: number;
  // Heights in px on one linear scale: the cost at Dell's timer and at d*.
  atDefault: number;
  atBest: number;
  best: boolean;
}

// One slot per hour. The scale is linear and shared, so a bar that vanishes
// is a cost that is small beside the peak, which is the point.
export function bars(plan: PlanResponse, width: number, height: number): Bar[] {
  const top = Math.max(...plan.rows.map((r) => Math.max(r.defaultCost, r.weightedCost)));
  const slot = width / plan.rows.length;
  const px = (cost: number) => (top > 0 ? (height * cost) / top : 0);
  return plan.rows.map((r) => ({
    hour: r.hour,
    x: r.hour * slot + slot * 0.15,
    w: slot * 0.7,
    atDefault: px(r.defaultCost),
    atBest: px(r.weightedCost),
    best: r.hour === plan.bestHour,
  }));
}

// Why the timer is what it is at this hour, in one or two sentences.
export function timerReason(row: UpgradePlan, plan: PlanResponse): string {
  const at = hourLabel(row.hour);
  if (row.clamp === "ceiling") {
    const balance =
      row.balanceS === null
        ? "No timer balances the two costs, because nothing waits."
        : `The two costs would balance at ${fmtSeconds(row.balanceS)}.`;
    return (
      `Held at the ${fmtSeconds(plan.delayMaxS)} ceiling. At ${at} one leaf carries ` +
      `nearly everything, so a longer wait costs almost nothing. ${balance}`
    );
  }
  if (row.clamp === "floor") {
    return (
      `Held at the ${fmtSeconds(plan.delayMinS)} floor. At ${at} so much traffic waits ` +
      `on one leaf that opening the ports early is cheaper at this weight.`
    );
  }
  return (
    `At ${fmtSeconds(row.delayRestoreS)} the chance that leaf B's tables are still not ` +
    `ready is ${fmtPercent(row.pBlackhole)}. A second more of waiting would cost as much ` +
    `as it saves in dropped traffic.`
  );
}

// What the timer changes against Dell's default at this hour.
export function againstDefault(row: UpgradePlan, plan: PlanResponse): string {
  const d = fmtSeconds(plan.defaultDelayS);
  if (row.savingPercent < 0.05) return `The same cost as ${d}.`;
  const pct = row.savingPercent >= 99.5 ? "over 99%" : `${Math.round(row.savingPercent)}%`;
  return `${pct} below the cost at Dell's ${d}.`;
}

// The chart for a reader who cannot see it.
export function chartSummary(plan: PlanResponse): string {
  const best = plan.rows[plan.bestHour];
  const peak = plan.rows[plan.peakHour];
  return (
    `Estimated cost of upgrading one leaf, by starting hour. Cheapest at ` +
    `${hourLabel(best.hour)} with a ${fmtSeconds(best.delayRestoreS)} timer: ` +
    `${fmtCost(best.weightedCost)} against ${fmtCost(best.defaultCost)} at Dell's ` +
    `${fmtSeconds(plan.defaultDelayS)}. Dearest at ${hourLabel(peak.hour)} with a ` +
    `${fmtSeconds(peak.delayRestoreS)} timer: ${fmtCost(peak.weightedCost)} against ` +
    `${fmtCost(peak.defaultCost)}.`
  );
}

// The two ways to schedule leaf A after leaf B.
export function secondLeaf(plan: PlanResponse): string[] {
  const { sameNight: s, nextDay: n } = plan;
  return [
    `Same night: leaf B at ${hourLabel(s.hourB)}, leaf A at ${hourLabel(s.hourA)}, ` +
      `cost ${fmtCost(s.weightedCost)} for both.`,
    `A day apart: both at ${hourLabel(n.hourB)}, cost ${fmtCost(n.weightedCost)} for both.`,
  ];
}

export const BASIS_LABEL: Record<string, string> = {
  dell: "Dell",
  engine: "from the trace",
  estimate: "estimate",
};
