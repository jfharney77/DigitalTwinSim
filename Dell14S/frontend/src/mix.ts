// The mix arithmetic the sliders need on every move. It mirrors
// backend/app/power.py (mix_hours, max_share_for); the wattages and hours come
// from GET /api/mix, so no coefficient lives here.
import type { MixRow, MixWorkload } from "./types";

export const WORKLOADS: MixWorkload[] = ["productivity", "streaming", "video"];

export type Shares = Record<MixWorkload, number>;

export const EQUAL_THIRDS: Shares = {
  productivity: 1 / 3,
  streaming: 1 / 3,
  video: 1 / 3,
};

const hoursOf = (rows: MixRow[], w: MixWorkload) =>
  rows.find((r) => r.workload === w)!.hours;

/** 70 Wh over the time-weighted watts, in hour space so 100% is exact. */
export function mixHours(rows: MixRow[], shares: Shares): number {
  let total = 0;
  let inverse = 0;
  for (const w of WORKLOADS) {
    if (shares[w] > 0) {
      total += shares[w];
      inverse += shares[w] / hoursOf(rows, w);
    }
  }
  return total / inverse;
}

/** Share of the pack each workload takes. */
export function energyShares(rows: MixRow[], shares: Shares): Shares {
  const hours = mixHours(rows, shares);
  return Object.fromEntries(
    WORKLOADS.map((w) => [w, (shares[w] * hours) / hoursOf(rows, w)]),
  ) as Shares;
}

/** Set one share; the other two keep their proportion and fill the rest. */
export function setShare(shares: Shares, which: MixWorkload, value: number): Shares {
  const others = WORKLOADS.filter((w) => w !== which);
  const before = others.reduce((sum, w) => sum + shares[w], 0);
  const next = { ...shares, [which]: value };
  for (const w of others) {
    next[w] = (1 - value) * (before > 0 ? shares[w] / before : 0.5);
  }
  return next;
}

/** How the non-productivity time splits; even when there is none. */
export function streamingOfRest(shares: Shares): number {
  const rest = shares.streaming + shares.video;
  return rest > 1e-9 ? shares.streaming / rest : 0.5;
}

/** The productivity shares [smallest, largest] that reach `target` hours. */
export function productivityRange(
  rows: MixRow[],
  batteryWh: number,
  target: number,
  streaming: number,
): [number, number] | null {
  const budget = batteryWh / target + 1e-9;
  const work = batteryWh / hoursOf(rows, "productivity");
  const rest =
    (streaming * batteryWh) / hoursOf(rows, "streaming") +
    ((1 - streaming) * batteryWh) / hoursOf(rows, "video");
  const noneFits = rest <= budget;
  const allFits = work <= budget;
  if (noneFits && allFits) return [0, 1];
  if (!noneFits && !allFits) return null;
  const edge = Math.min(1, Math.max(0, (budget - rest) / (work - rest)));
  return noneFits ? [0, edge] : [edge, 1];
}
