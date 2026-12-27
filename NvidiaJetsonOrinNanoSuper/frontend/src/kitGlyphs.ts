// The arithmetic behind the two layers KitView draws when it is given the
// step (DCI-141): the clock bars inside each power-mode row, and the watt
// bucket beside the module. Pure: no React, no DOM, no palette. Tested in
// frontend/test/kitGlyphs.test.ts against the engine's own traces.
import type { ModeState, PowerMode } from "./types";

export type ClockColumn = "cpu" | "gpu" | "memory";

export const CLOCK_COLUMNS: readonly ClockColumn[] = ["cpu", "gpu", "memory"];

export interface ClockBar {
  column: ClockColumn;
  // The row's cap for this column, in MHz, as the mode table gives it.
  mhz: number;
  // The cap over the largest cap any drawn row has in this column, 0 to 1.
  fraction: number;
}

export interface ClockRow {
  // The mode row's id in the table ("super-25w").
  id: string;
  // The map region that draws the row ("mode-25w").
  regionId: string;
  name: string;
  // The row's module budget in watts; null for MAXN SUPER, which has none.
  budgetWatts: number | null;
  budgetLabel: string;
  // True for the row in force.
  lit: boolean;
  bars: ClockBar[];
}

const CAP: Record<ClockColumn, (m: PowerMode) => number> = {
  cpu: (m) => m.cpuMaxMhz,
  gpu: (m) => m.gpuMaxMhz,
  memory: (m) => m.memoryMaxMhz,
};

// Three bar lengths for every row of the table the map draws (a row with a
// `regionId`). Each length is the row's cap over the largest cap among the
// drawn rows in the same column, so the three rows compare on one scale.
// `inForce` is the name of the mode in force ("25W"), or null when no row is.
export function clockBars(rows: readonly PowerMode[], inForce: string | null): ClockRow[] {
  const drawn = rows.filter((m) => m.regionId !== null);
  const max = {} as Record<ClockColumn, number>;
  for (const column of CLOCK_COLUMNS) {
    max[column] = Math.max(0, ...drawn.map(CAP[column]));
  }
  return drawn.map((m) => ({
    id: m.id,
    regionId: m.regionId as string,
    name: m.name,
    budgetWatts: m.budgetWatts,
    budgetLabel: m.budgetWatts === null ? "no budget" : `${formatWatts(m.budgetWatts)} W`,
    lit: inForce !== null && m.name === inForce,
    bars: CLOCK_COLUMNS.map((column) => {
      const mhz = CAP[column](m);
      return { column, mhz, fraction: max[column] > 0 ? mhz / max[column] : 0 };
    }),
  }));
}

export type WattColumn = "cpu" | "gpu" | "memory" | "soc";

export interface WattSegment {
  column: WattColumn;
  watts: number;
  // Watts below this segment in the stack: where it starts, from the floor.
  from: number;
}

export interface WattBucket {
  // Bottom-up: CPU, GPU, memory, the rest of the SoC.
  segments: WattSegment[];
  // The segments' sum, which is the step's moduleWatts.
  moduleWatts: number;
  // The row's budget in watts: the bucket's rim.
  rim: number;
  // rim − moduleWatts: the part of the bucket left empty.
  headroom: number;
  // Module watts above the rim. The engine's ledger keeps this at zero.
  over: number;
}

// How far the four columns may miss the step's moduleWatts, in watts.
export const SUM_TOLERANCE_W = 0.05;

// The module's watts at one step, stacked against the row's budget. Returns
// null while the module is off. Throws when the four columns do not sum to
// `moduleWatts`: a bucket that does not add up must not be drawn.
export function wattBucket(state: ModeState): WattBucket | null {
  if (!state.powered) return null;
  const columns: [WattColumn, number][] = [
    ["cpu", state.cpuWatts],
    ["gpu", state.gpuWatts],
    ["memory", state.memoryWatts],
    ["soc", state.socWatts],
  ];
  let from = 0;
  const segments: WattSegment[] = [];
  for (const [column, watts] of columns) {
    segments.push({ column, watts, from });
    from += watts;
  }
  if (Math.abs(from - state.moduleWatts) > SUM_TOLERANCE_W) {
    throw new Error(
      `step ${state.step}: CPU, GPU, memory and SoC sum to ${from.toFixed(2)} W, ` +
        `and the step's module draw is ${state.moduleWatts.toFixed(2)} W`,
    );
  }
  const rim = state.modeBudgetWatts;
  return {
    segments,
    moduleWatts: state.moduleWatts,
    rim,
    headroom: rim - state.moduleWatts,
    over: Math.max(0, state.moduleWatts - rim),
  };
}

// "25" for 25, "7.5" for 7.5: a budget is written the way the mode is named.
export function formatWatts(watts: number): string {
  return Number.isInteger(watts) ? String(watts) : watts.toFixed(1);
}

export function formatMhz(mhz: number): string {
  return mhz.toLocaleString("en-US");
}
