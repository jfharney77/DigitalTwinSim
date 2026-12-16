// The grid-loss test as plain data (DCI-241): what each GPU-zone supply is
// rated to deliver, and what is left of the zone when a whole grid goes.
// Pure: the drawing reads everything from here. Every figure is a nameplate
// budget, as everywhere in this twin.

import type { PowerOnState, ServerRegion } from "./types";

type GridId = "A" | "B";

export interface SupplyBar {
  id: string;
  grid: GridId;
  /** The supply's rating at high line: the full height of the bar. */
  fullW: number;
  /** Its rating at this step's line voltage: where the notch sits. */
  ratedW: number;
  /** What it delivers now: the rating, or 0 once it has failed. */
  liveW: number;
  failed: boolean;
}

type SupplyState = Pick<
  PowerOnState,
  "powered" | "psuWatts" | "deratingPerPsuWatts" | "failedRegions"
>;

/** One bar per GPU-zone supply; none while the server is off. */
export function supplyBars(
  state: SupplyState,
  regions: Pick<ServerRegion, "id" | "grid">[],
): SupplyBar[] {
  if (!state.powered) return [];
  return regions.flatMap((r) => {
    // PSU 1 and 2 feed the CPU zone, which has its own budget.
    if (!r.grid || r.id === "psu-1" || r.id === "psu-2") return [];
    const failed = state.failedRegions.includes(r.id);
    return [
      {
        id: r.id,
        grid: r.grid,
        fullW: state.psuWatts + state.deratingPerPsuWatts,
        ratedW: state.psuWatts,
        liveW: failed ? 0 : state.psuWatts,
        failed,
      },
    ];
  });
}

export interface LossBar {
  lost: GridId;
  /** What the other grid still delivers. */
  leftW: number;
  /** leftW minus the load. Negative: short. */
  headroomW: number;
  /** The smaller of the two, so the one that sets the guarantee. Both, on a tie. */
  guarantee: boolean;
}

export interface GridLoss {
  bars: [LossBar, LossBar];
  loadW: number;
  headroomW: number;
  verdict: "spare" | "short";
}

type LossState = Pick<
  PowerOnState,
  "gpuZoneGridAWatts" | "gpuZoneGridBWatts" | "gpuZoneLoadWatts"
>;

export function gridLoss(state: LossState): GridLoss {
  const { gpuZoneGridAWatts: a, gpuZoneGridBWatts: b, gpuZoneLoadWatts: loadW } = state;
  const least = Math.min(a, b);
  const bar = (lost: GridId, leftW: number): LossBar => ({
    lost,
    leftW,
    headroomW: leftW - loadW,
    guarantee: leftW === least,
  });
  return {
    bars: [bar("A", b), bar("B", a)],
    loadW,
    headroomW: least - loadW,
    verdict: least >= loadW ? "spare" : "short",
  };
}

export function watts(w: number): string {
  return `${w.toLocaleString("en-US")} W`;
}

export function headroomText(w: number): string {
  return w < 0 ? `${watts(-w)} short` : `${watts(w)} spare`;
}

/** The strip read aloud: one sentence per grid. */
export function gridLossSentence(loss: GridLoss): string {
  return loss.bars
    .map(
      (b) =>
        `If grid ${b.lost} is lost, ${watts(b.leftW)} against ` +
        `a load of ${watts(loss.loadW)}: ${headroomText(b.headroomW)}.`,
    )
    .join(" ");
}
