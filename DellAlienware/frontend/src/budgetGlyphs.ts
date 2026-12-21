// The adapter's budget as drawing numbers (DCI-401). Pure: PowerState and the
// adapter in, lengths and widths out. PowerPathView draws them; the engine
// decides every watt (budgetW and chargeCeilingW come from engine.py's emit).
import type { AdapterOption, PowerState } from "./types";

type BudgetState = Pick<
  PowerState,
  "acW" | "systemW" | "chargeW" | "batteryW" | "phase" | "budgetW" | "chargeCeilingW"
>;
type Rated = Pick<AdapterOption, "watts" | "recognized">;

export interface GaugeFill {
  ratingW: number; // the bar's full length
  fillW: number; // drawn from the adapter on this step
  overflowW: number; // system demand past the rating, which the pack supplies
  withheldW: number; // rating the EC will not budget (unrecognized adapter)
  fraction: number; // fillW / ratingW
}

const round1 = (w: number) => Math.round(w * 10) / 10;

export function gaugeFill(state: BudgetState, adapter: Rated): GaugeFill {
  const ratingW = adapter.watts;
  const fillW = Math.max(0, Math.min(state.acW, ratingW));
  const budgetW = state.budgetW ?? 0;
  // Only once the EC has set a budget: before that nothing is granted yet, and
  // the pack's standby draw on an unplugged step is not an overflow.
  const overflowW = budgetW > 0 ? round1(Math.max(0, state.systemW - ratingW)) : 0;
  const withheldW =
    !adapter.recognized && budgetW > 0 ? round1(Math.max(0, ratingW - budgetW)) : 0;
  return {
    ratingW,
    fillW,
    overflowW,
    withheldW,
    fraction: ratingW > 0 ? fillW / ratingW : 0,
  };
}

// Stroke width for a flow carrying `watts`, in viewBox units: a hairline so a
// 3 W standby flow stays visible, plus up to 2.0 at maxW. Monotone and clamped.
export const FLOW_HAIRLINE = 0.25;
export const FLOW_SPAN = 2.0;

export function flowWidth(watts: number, maxW = 400): number {
  const w = Math.max(0, Math.min(watts, maxW));
  return FLOW_HAIRLINE + (FLOW_SPAN * w) / maxW;
}

export interface Squeeze {
  liveW: number; // what the pack is getting
  ghostW: number; // what the charger would take with no budget limit
  reason: "budget";
}

const RUNNING = new Set(["boot", "load", "steady"]);

// While the machine runs, the charger gets what the load leaves. A ghost of
// the full rate is drawn only then, and only while some charge still flows:
// a taper before boot, the hold band and a disabled charger are not the budget.
export function squeeze(state: BudgetState): Squeeze | null {
  const ghostW = state.chargeCeilingW ?? 0;
  if (!RUNNING.has(state.phase)) return null;
  if (state.chargeW <= 0 || state.chargeW >= ghostW) return null;
  return { liveW: state.chargeW, ghostW, reason: "budget" };
}

// Viewbox units per watt for the gauge: the rating and any overflow share one
// scale, and a 400 W bar would fill `span`. A wider total shrinks the scale so
// the overflow never runs off the drawing.
export function gaugeScale(g: GaugeFill, span: number, fullW = 400): number {
  return span / Math.max(fullW, g.ratingW + g.overflowW);
}

// The sentence the schematic's aria-label ends with.
export function gaugeSentence(g: GaugeFill): string {
  let s = `Adapter ${round1(g.fillW)} of ${g.ratingW} watts`;
  if (g.overflowW > 0) s += `, the pack adds ${g.overflowW}`;
  if (g.withheldW > 0) s += `, ${g.withheldW} withheld by the EC`;
  return `${s}.`;
}
