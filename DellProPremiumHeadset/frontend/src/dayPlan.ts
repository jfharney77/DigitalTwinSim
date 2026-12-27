// The same sum as backend/app/battery.py's day(), so the planner answers on
// the static site too. Dell's hours come from the server;
// test/dayPlan.test.ts holds this file to the Python module.

export interface Published {
  capacityMah: number;
  listenAncOffH: number;
  listenAncOnH: number;
  talkAncOffH: number;
  talkAncOnH: number;
  quickChargeMah: number;
}

export interface Day {
  callsH: number;
  listenH: number;
  hours: number;
  anc: boolean;
  talkMa: number;
  listenMa: number;
  callsMah: number;
  listenMah: number;
  mah: number;
  shareOfPackPct: number;
  daysPerCharge: number | null;
  quickChargeShareOfDayPct: number | null;
}

const r6 = (x: number) => Math.round(x * 1e6) / 1e6;

// Hours of calls cannot exceed hours worn; the page clamps before calling.
export function day(p: Published, callsH: number, anc: boolean, hours: number): Day {
  const talkMa = p.capacityMah / (anc ? p.talkAncOnH : p.talkAncOffH);
  const listenMa = p.capacityMah / (anc ? p.listenAncOnH : p.listenAncOffH);
  const listenH = hours - callsH;
  const callsMah = callsH * talkMa;
  const listenMah = listenH * listenMa;
  const mah = callsMah + listenMah;
  return {
    callsH,
    listenH,
    hours,
    anc,
    talkMa: r6(talkMa),
    listenMa: r6(listenMa),
    callsMah: r6(callsMah),
    listenMah: r6(listenMah),
    mah: r6(mah),
    shareOfPackPct: r6((100 * mah) / p.capacityMah),
    daysPerCharge: mah > 0 ? r6(p.capacityMah / mah) : null,
    quickChargeShareOfDayPct: mah > 0 ? r6((100 * p.quickChargeMah) / mah) : null,
  };
}

// Keep the hours of calls inside the hours worn when either slider moves.
export function clampCalls(callsH: number, hours: number): number {
  return Math.max(0, Math.min(callsH, hours));
}
