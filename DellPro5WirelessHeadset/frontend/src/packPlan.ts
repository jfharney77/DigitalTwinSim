// The same sums as backend/app/pack.py, so the planner answers on the static
// site too. Dell's hours and the twin's assumptions come from the server;
// test/packPlan.test.ts holds this file to the Python module.

export interface Hours {
  capacityMah: number;
  listenAncOffH: number;
  listenAncOnH: number;
  talkAncOffH: number;
  talkAncOnH: number;
}

export interface Assumptions {
  cycleFadePerCycle: number;
  calendarFadePerYear: number;
  weeksPerYear: number;
  endOfLife: number;
  warrantyYears: number;
}

export interface Second {
  rests: { id: string; calCoef: number }[];
  cycCoef: number;
  zCal: number;
  zCyc: number;
  horizonYears: number;
}

export interface Plan {
  talkMa: number;
  listenMa: number;
  weekMah: number;
  cyclesPerWeek: number;
  cyclesPerYear: number;
  cycleFadePctPerYear: number;
  calendarFadePctPerYear: number;
  fadePctPerYear: number;
  yearsToEnd: number;
  cyclesAtEnd: number;
  calendarShare: number;
  capacityAtWarrantyPct: number;
  outlivesWarranty: boolean;
  packsPer100PerYear: number;
  listenAncOffHAtEnd: number;
}

const r6 = (x: number) => Math.round(x * 1e6) / 1e6;

export function plan(
  h: Hours,
  callH: number,
  listenH: number,
  anc: "on" | "off",
  a: Assumptions,
): Plan {
  const talkMa = h.capacityMah / (anc === "on" ? h.talkAncOnH : h.talkAncOffH);
  const listenMa = h.capacityMah / (anc === "on" ? h.listenAncOnH : h.listenAncOffH);
  const weekMah = callH * talkMa + listenH * listenMa;
  const cyclesPerYear = (weekMah / h.capacityMah) * a.weeksPerYear;
  const cyc = a.cycleFadePerCycle * cyclesPerYear;
  const cal = a.calendarFadePerYear;
  const years = (1 - a.endOfLife) / (cyc + cal);
  return {
    talkMa: r6(talkMa),
    listenMa: r6(listenMa),
    weekMah: r6(weekMah),
    cyclesPerWeek: r6(weekMah / h.capacityMah),
    cyclesPerYear: r6(cyclesPerYear),
    cycleFadePctPerYear: r6(100 * cyc),
    calendarFadePctPerYear: r6(100 * cal),
    fadePctPerYear: r6(100 * (cyc + cal)),
    yearsToEnd: r6(years),
    cyclesAtEnd: r6(cyclesPerYear * years),
    calendarShare: r6(cal / (cyc + cal)),
    capacityAtWarrantyPct: r6(100 * Math.max(0, 1 - (cyc + cal) * a.warrantyYears)),
    outlivesWarranty: years > a.warrantyYears,
    packsPer100PerYear: r6(100 / years),
    listenAncOffHAtEnd: r6(a.endOfLife * h.listenAncOffH),
  };
}

// Years to the end-of-life line on the shared ageing model, by bisection on
// loss(y) = calCoef (365 y)^zCal + cycCoef (cyclesPerYear y)^zCyc.
// null when the line is not reached inside the horizon.
export function secondYears(
  cyclesPerYear: number,
  calCoef: number,
  s: Second,
  endOfLife: number,
): number | null {
  const loss = (y: number) =>
    calCoef * Math.pow(365 * y, s.zCal) + s.cycCoef * Math.pow(cyclesPerYear * y, s.zCyc);
  const target = 1 - endOfLife;
  let lo = 0;
  let hi = s.horizonYears;
  if (loss(hi) < target) return null;
  for (let i = 0; i < 60; i += 1) {
    const mid = (lo + hi) / 2;
    if (loss(mid) < target) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}
