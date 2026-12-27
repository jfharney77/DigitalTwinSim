// DCI-124: the geometry and the words of the rebalance chart. Pure, so it
// can be tested under node (test/rebalanceChart.test.ts). Every number comes
// from the backend's RebalancePlan; nothing here computes a duration or an
// exposure.
import type { RebalanceOrderRow, RebalancePlan } from "./types.ts";

export const CHART = { width: 320, height: 132, left: 6, right: 6, top: 8, bottom: 8 };

// How each order's line is told apart without relying on colour.
export const DASH: Record<string, string> = {
  index: "2 4",
  random: "7 4",
  chunk: "",
};

export interface Point {
  x: number;
  y: number;
}

const innerW = () => CHART.width - CHART.left - CHART.right;
const innerH = () => CHART.height - CHART.top - CHART.bottom;

// x is the fraction of the move done, y the share of chunks protected.
export function place(done: number, share: number): Point {
  return {
    x: CHART.left + done * innerW(),
    y: CHART.top + (1 - share) * innerH(),
  };
}

export function curvePoints(row: RebalanceOrderRow): Point[] {
  const last = row.protected.length - 1;
  return row.protected.map((share, i) => place(i / last, share));
}

export function polyline(points: readonly Point[]): string {
  return points.map((p) => `${+p.x.toFixed(2)},${+p.y.toFixed(2)}`).join(" ");
}

// Horizontal grid lines at 0, 50 and 100 percent of chunks.
export function gridLines(): { share: number; y: number }[] {
  return [0, 0.5, 1].map((share) => ({ share, y: place(0, share).y }));
}

// The hour marks under the chart: start, half way, end.
export function hourMarks(plan: RebalancePlan): string[] {
  return [0, 0.5, 1].map((f) => `${hours(f * plan.hours)} h`);
}

export function hours(h: number): string {
  return h.toFixed(1).replace(/\.0$/, "") === "0" ? "0" : h.toFixed(1);
}

export function percentOfJob(row: RebalanceOrderRow): string {
  return `${Math.round(row.exposureFraction * 1000) / 10}%`;
}

export function headline(plan: RebalancePlan): string {
  return (
    `${plan.movedTb} TB to move: ${plan.perNodeTb} TB out of each of the ` +
    `${plan.oldNodes} old nodes and ${plan.perNodeTb} TB into each of the ` +
    `${plan.newNodes} new ones. At ${plan.mbSPerNode} MB/s into each new ` +
    `node that takes ${hours(plan.hours)} hours. The rate is ` +
    `${plan.rateNote}.`
  );
}

export function rule(plan: RebalancePlan): string {
  return (
    `A chunk survives ${plan.toleranceAfter} node losses only when all of ` +
    `its moved fragments have landed, and ${plan.toleranceDuring} until ` +
    `then. The order of the moves decides how long it waits.`
  );
}

export function chartSummary(plan: RebalancePlan): string {
  const parts = plan.orders.map(
    (o) => `${o.label}: ${hours(o.exposureHours)} hours on average`,
  );
  return (
    `Share of chunks that survive ${plan.toleranceAfter} node losses ` +
    `against hours into a ${hours(plan.hours)} hour rebalance, for three ` +
    `orders. ${parts.join("; ")}.`
  );
}

// The counter lines the telemetry panel shows from the rebalance step on.
export function counterLines(
  state: { movedTb: number; rebalanceHours: number; rebalanceOrder: string; exposureHours: number },
  plan: RebalancePlan | null,
): { label: string; value: string }[] {
  if (state.rebalanceHours <= 0) return [];
  const order = plan?.orders.find((o) => o.id === state.rebalanceOrder);
  // The first words of the order's label: "by chunk", "random".
  const how = (order?.label ?? state.rebalanceOrder).split(",")[0];
  return [
    { label: "data moved by the rebalance", value: `${state.movedTb} TB` },
    {
      label: "time to move it (illustrative rate)",
      value: `${hours(state.rebalanceHours)} h`,
    },
    {
      label: "mean wait for the wider protection",
      value: `${hours(state.exposureHours)} h ${how}`,
    },
  ];
}
