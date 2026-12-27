import type { SimState } from "./types";

/**
 * The heat exchanger's two streams as the loop map draws them (DCI-036).
 *
 * The map's pipes fix the directions: facility water enters the exchanger
 * at the top and leaves at the bottom; rack coolant comes back from the
 * pumps at the bottom and leaves for the supply manifold at the top. So the
 * top is the cold end (facility water in, coolant out) and the bottom is
 * the hot end (coolant in, facility water out).
 *
 * Every number is read from the trace; nothing is computed here but the
 * two differences and the cross check.
 *
 * Worked examples, from the engine after DCI-018 (counterflow ε-NTU):
 * - Default, five banks (200 kW) on 17 °C water, valve throttled to hold
 *   32 °C: facility 17.0 → 38.7 °C, coolant 40.9 → 32.0 °C. Cold-end gap
 *   (the approach) 15.0 K, hot-end gap 2.2 K: a trickle of water leaving
 *   almost as hot as the coolant.
 * - Rated, 220 kW with the valve wide open: facility 17.0 → 23.0 °C,
 *   coolant 29.8 → 20.0 °C. Gaps 3.0 K and 6.8 K.
 * - Before DCI-018 (a 7 kW/K lump): 31.4 K and 35.2 K.
 */
export interface HxStreams {
  /** Facility water arriving (top) and leaving (bottom), °C. */
  facIn: number;
  facOut: number;
  /** Rack coolant arriving from the rack (bottom) and leaving (top), °C. */
  rackIn: number;
  rackOut: number;
  /** Cold-end gap: coolant out minus facility water in (approachC). */
  coldGap: number;
  /** Hot-end gap: coolant in minus facility water out (hotEndGapC). */
  hotGap: number;
  /** Facility water leaves warmer than the coolant arrives: a true cross. */
  hotCross: boolean;
  /** Facility water arrives warmer than the coolant leaves (after a
   *  facility-temperature step, before the loop has warmed): no heat can
   *  cross until it does. */
  coldCross: boolean;
}

const EPS = 0.01; // the trace's temperatures are rounded to 0.01 K

export function hxStreams(s: SimState): HxStreams {
  return {
    facIn: s.facSupplyC,
    facOut: s.facReturnC,
    rackIn: s.secReturnC,
    rackOut: s.hxOutC,
    coldGap: s.approachC,
    hotGap: s.hotEndGapC,
    hotCross: s.facReturnC > s.secReturnC + EPS,
    coldCross: s.facSupplyC > s.hxOutC + EPS,
  };
}

/** One sentence for the exchanger's accessible description. */
export function hxCrossNote(h: HxStreams): string | null {
  if (h.hotCross) {
    return `Temperature cross: facility water leaves at ${h.facOut.toFixed(1)} °C, warmer than the ${h.rackIn.toFixed(1)} °C coolant arriving. A counterflow exchanger cannot do that; something else in the model is wrong.`;
  }
  if (h.coldCross) {
    return `Facility water arrives at ${h.facIn.toFixed(1)} °C, warmer than the ${h.rackOut.toFixed(1)} °C coolant in the plates, so no heat crosses until the coolant warms past it.`;
  }
  return null;
}
