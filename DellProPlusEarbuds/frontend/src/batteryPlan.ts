// The same sum as backend/app/battery.py for one music block then one call
// block, so the sliders answer on the static site too. The ratings come from
// the server; test/batteryPlan.test.ts holds this to the Python module.
export interface BatteryRates {
  mediaRatedH: number;
  callRatedH: number;
  quickChargeMediaH: number;
}

export interface Plan {
  mediaShare: number;
  callShare: number;
  chargeUsed: number;
  chargeLeft: number;
  overflow: number;
  fits: boolean;
  stop: { index: number; kind: "media" | "call"; hoursIntoBlock: number } | null;
  quickChargesNeeded: number;
}

const EPS = 1e-9;
const r9 = (x: number) => Math.round(x * 1e9) / 1e9;

export function plan(mediaH: number, callH: number, rates: BatteryRates): Plan {
  const mediaShare = mediaH / rates.mediaRatedH;
  const callShare = callH / rates.callRatedH;
  const used = mediaShare + callShare;
  const overflow = Math.max(0, used - 1);
  let stop: Plan["stop"] = null;
  if (mediaShare > 1 + EPS) {
    stop = { index: 0, kind: "media", hoursIntoBlock: rates.mediaRatedH };
  } else if (used > 1 + EPS) {
    const left = Math.max(0, 1 - mediaShare);
    stop = { index: 1, kind: "call", hoursIntoBlock: r9(left * rates.callRatedH) };
  }
  const quickShare = rates.quickChargeMediaH / rates.mediaRatedH;
  return {
    mediaShare: r9(mediaShare),
    callShare: r9(callShare),
    chargeUsed: r9(used),
    chargeLeft: r9(Math.max(0, 1 - used)),
    overflow: r9(overflow),
    fits: stop === null,
    stop,
    quickChargesNeeded: overflow > EPS ? Math.ceil(overflow / quickShare - EPS) : 0,
  };
}
