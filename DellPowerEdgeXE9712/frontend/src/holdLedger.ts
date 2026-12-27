// DCI-374: hold the rack or run the survivors. Every GPU-hour is the
// backend's (app/hold.py, GET /api/hold); this picks the row the reader's
// choices name and turns it into bar lengths. Pure.

export type HoldVerdict = "hold" | "run-survivors" | "even";

export interface HoldRow {
  jobGpus: number;
  restartMinutes: number;
  waitingGpuHours: number;
  movingGpuHours: number;
  survivorsGpuHours: number;
  savingGpuHours: number;
  verdict: HoldVerdict;
}

export interface HoldResponse {
  gpus: number;
  survivorGpus: number;
  jobGpus: number;
  wholeDomain: boolean;
  waitSeconds: number;
  waitMinutes: number;
  restartMinutes: number;
  holdGpuHours: number;
  result: HoldRow | null;
  verdict: HoldVerdict;
  breakevenRestartMinutes: number | null;
  breakevenWaitMinutes: number | null;
  grid: HoldRow[];
  basis: string;
  intro: string;
  wholeDomainReason: string;
  assumptions: string[];
  sources: { label: string; url: string }[];
}

export function pickRow(grid: readonly HoldRow[], jobGpus: number, restartMin: number): HoldRow | null {
  return grid.find((r) => r.jobGpus === jobGpus && r.restartMinutes === restartMin) ?? null;
}

export const jobSizes = (grid: readonly HoldRow[]): number[] =>
  [...new Set(grid.map((r) => r.jobGpus))].sort((a, b) => a - b);

export const restartTimes = (grid: readonly HoldRow[]): number[] =>
  [...new Set(grid.map((r) => r.restartMinutes))].sort((a, b) => a - b);

/** The restart time at which the two choices cost the same: (g / G) x T. */
export function breakevenMinutes(data: Pick<HoldResponse, "gpus" | "waitSeconds">, jobGpus: number): number {
  return ((jobGpus / data.gpus) * data.waitSeconds) / 60;
}

/** One scale for every bar the panel can show, so nothing rescales as the
 * slider moves: the longest of holding and any offered way of running. */
export function scaleMax(data: Pick<HoldResponse, "holdGpuHours" | "grid">): number {
  return Math.max(data.holdGpuHours, ...data.grid.map((r) => r.survivorsGpuHours));
}

/** Bar lengths as shares of the scale. The hold bar's end is also where the
 * survivors' bar would end at break-even, so it is the break-even line. */
export function bars(
  data: Pick<HoldResponse, "holdGpuHours" | "grid">,
  row: HoldRow | null,
): { hold: number; waiting: number; moving: number } {
  const max = scaleMax(data);
  return {
    hold: data.holdGpuHours / max,
    waiting: row ? row.waitingGpuHours / max : 0,
    moving: row ? row.movingGpuHours / max : 0,
  };
}

const h1 = (v: number) => v.toFixed(1);

/** The verdict as one sentence, from the numbers. */
export function verdictText(data: HoldResponse, row: HoldRow | null, wholeDomain: boolean): string {
  if (wholeDomain || !row) {
    return `Hold. The job needs all ${data.gpus} GPUs, so ${h1(data.holdGpuHours)} GPU-hours idle either way.`;
  }
  const even = h1(breakevenMinutes(data, row.jobGpus));
  if (row.verdict === "run-survivors") {
    return `Run the survivors: ${h1(row.survivorsGpuHours)} GPU-hours idle against ${h1(data.holdGpuHours)} held, ${h1(row.savingGpuHours)} saved. The two are equal when moving back takes ${even} minutes.`;
  }
  if (row.verdict === "even") {
    return `Even: both choices idle ${h1(data.holdGpuHours)} GPU-hours when moving back takes ${even} minutes.`;
  }
  return `Hold: running the survivors would idle ${h1(row.survivorsGpuHours)} GPU-hours against ${h1(data.holdGpuHours)} held, ${h1(-row.savingGpuHours)} more. The two are equal when moving back takes ${even} minutes.`;
}
