// TI-063: the panel's sliders. The counts come from GET /api/reliability; only
// the two divisions by an MTBF are redone here, so the sliders work on a
// static build too. test/reliabilityMath.test.ts holds these to the backend's
// figures (backend/app/reliability.py).
import type { ReliabilityDesign } from "./types";

const HOURS_PER_WEEK = 168;
const HOURS_PER_YEAR = 8760;

export interface Rates {
  hoursPerSwitchFailure: number;
  hoursPerLinkEndFailure: number;
  interruptsPerWeek: number;
  cuttingInterruptsPerWeek: number;
  strandedEndpointHoursPerYear: number;
  // Link ends' share of all failures, 0 to 1.
  linkShare: number;
}

export function rates(
  d: ReliabilityDesign,
  switchMtbf: number,
  linkEndMtbf: number,
  repairHours: number,
): Rates {
  const perHour = d.switches / switchMtbf + d.linkEnds / linkEndMtbf;
  const cutting = d.leaves / switchMtbf + d.accessLinkEnds / linkEndMtbf;
  return {
    hoursPerSwitchFailure: switchMtbf / d.switches,
    hoursPerLinkEndFailure: linkEndMtbf / d.linkEnds,
    interruptsPerWeek: HOURS_PER_WEEK * perHour,
    cuttingInterruptsPerWeek: HOURS_PER_WEEK * cutting,
    strandedEndpointHoursPerYear:
      ((d.leaves * HOURS_PER_YEAR) / switchMtbf) * d.endpointsPerLeaf * repairHours,
    linkShare: d.linkEnds / linkEndMtbf / perHour,
  };
}

export function hoursText(h: number): string {
  return h >= 100 ? Math.round(h).toLocaleString("en-US") : h.toFixed(1);
}

export function shareText(share: number): string {
  const pct = Math.round(share * 100);
  return pct >= 50
    ? `Link ends are ${pct}% of all failures on two tiers, so the optics count drives the figure.`
    : `Switches are ${100 - pct}% of all failures on two tiers, so the switch count drives the figure.`;
}
