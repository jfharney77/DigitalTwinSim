// The arithmetic behind the fan bar on ChassisView (DCI-196): who asks what of
// the shared fans, what the winner alone costs, and which untouched sleds lose
// air when the fans slow. Pure; every number comes from the trace. Taking the
// highest request is this twin's fan rule, not something Dell publishes.

import type { PowerOnState } from "./types";

/** One colour per sled, sled 1 first: the lane stripe and its tick. */
export const SLED_COLOURS = ["#6fb7ff", "#f2b457", "#e58fc8", "#7fd39a"] as const;

export interface Tick {
  sled: number;
  percent: number;
  x: number;
  winner: boolean;
}

/** One tick per sled that asks for anything, on a 0 to 100 % bar. A removed or
 * unpowered sled asks for nothing and has no tick. */
export function requestTicks(state: PowerOnState, bar: { x: number; w: number }): Tick[] {
  return state.fanRequests.flatMap((percent, i) =>
    percent > 0
      ? [{ sled: i + 1, percent, x: bar.x + (bar.w * percent) / 100, winner: state.fanWinner === i + 1 }]
      : [],
  );
}

/** Ticks at the same request share one number label, such as "2·4". */
export function tickLabels(ticks: Tick[]): { x: number; text: string }[] {
  const by = new Map<number, Tick[]>();
  for (const t of ticks) by.set(t.percent, [...(by.get(t.percent) ?? []), t]);
  return [...by.values()].map((ts) => ({ x: ts[0].x, text: ts.map((t) => t.sled).join("·") }));
}

/** The fan watts the winning sled alone causes: the fans now, less the fans at
 * the next request down. 0 on a tie at the top, where no one sled sets them. */
export function winnerCost(state: PowerOnState): { watts: number; label: string } {
  const watts = state.fanWatts - state.fanWattsWithoutWinner;
  if (state.fanWinner === null) return { watts: 0, label: "no sled is asking" };
  if (watts === 0) return { watts, label: "no one sled sets the speed" };
  return { watts, label: `sled ${state.fanWinner} causes ${watts} W of fan` };
}

export function setBy(state: PowerOnState): string {
  if (state.fanWinner === null) return "Shared fans off";
  const top = state.fanRequests.filter((r) => r === state.fanPercent).length;
  return top > 1
    ? `Shared fans ${state.fanPercent} %, ${top} sleds tie`
    : `Shared fans ${state.fanPercent} %, set by sled ${state.fanWinner}`;
}

export interface AirLoss {
  sleds: number[];
  points: number;
}

/** Sleds whose own state did not change on a step where the fans slowed: less
 * air, the same draw. Null when nobody loses air. */
export function airLossOnStep(prev: PowerOnState | null | undefined, cur: PowerOnState): AirLoss | null {
  if (!prev || cur.fanPercent >= prev.fanPercent) return null;
  const sleds = cur.sledPhases.flatMap((p, i) =>
    p === prev.sledPhases[i] && p !== "off" && p !== "removed" ? [i + 1] : [],
  );
  return sleds.length ? { sleds, points: prev.fanPercent - cur.fanPercent } : null;
}

export function sledList(sleds: number[]): string {
  if (sleds.length === 1) return `sled ${sleds[0]}`;
  return `sleds ${sleds.slice(0, -1).join(", ")} and ${sleds[sleds.length - 1]}`;
}

/** The fill of a bar that runs to two supplies, so one supply is its middle. */
export function supplyFill(state: PowerOnState): number {
  return Math.min(1, state.supplyLoadPercent / 200);
}
