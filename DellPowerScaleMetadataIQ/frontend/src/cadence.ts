// DCI-328: the arithmetic behind the cadence panel's age bands and its
// sentences. Pure: no React, no fetch. Every figure comes from
// backend/app/cadence.py; this file places and words them. Tested by
// test/cadence.test.ts against a fixture the backend keeps current.

export interface BandCluster {
  id: string;
  name: string;
  cycleMinutes: number;
  meanAgeMinutes: number;
  worstAgeMinutes: number;
  jobShare: number;
  minPeriodMinutes: number;
}

export interface BandFleet {
  id: string;
  label: string;
  meanAgeMinutes: number;
  worstAgeMinutes: number;
  youngestAgeMinutes: number;
}

export interface Band {
  id: string;
  label: string;
  from: number; // youngest this part of the answer ever is, minutes
  to: number; // oldest
  mean: number;
  // Positions along the shared axis, percent of its width.
  leftPct: number;
  widthPct: number;
  meanPct: number;
}

// The slider's positions: fine where the trade is steep, coarse after.
export const PERIOD_STOPS = [5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 720, 1440];

export function nearestStop(period: number): number {
  let best = 0;
  PERIOD_STOPS.forEach((p, i) => {
    if (Math.abs(p - period) < Math.abs(PERIOD_STOPS[best] - period)) best = i;
  });
  return best;
}

export function periodText(minutes: number): string {
  if (minutes < 60) return `${minutes} minutes`;
  if (minutes % 60 === 0) return minutes === 60 ? "1 hour" : `${minutes / 60} hours`;
  return `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

export const min1 = (x: number) =>
  x.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const pct1 = (share: number) => `${min1(share * 100)}%`;

// One band per cluster and one for a question across all three. Every band
// shares one axis from 0 to the oldest any of them gets.
export function ageBands(clusters: BandCluster[], fleet: BandFleet | undefined): Band[] {
  const rows = clusters.map((c) => ({
    id: c.id,
    label: c.name,
    from: c.cycleMinutes,
    to: c.worstAgeMinutes,
    mean: c.meanAgeMinutes,
  }));
  if (fleet)
    rows.push({
      id: "fleet",
      label: "all three",
      from: fleet.youngestAgeMinutes,
      to: fleet.worstAgeMinutes,
      mean: fleet.meanAgeMinutes,
    });
  const top = Math.max(1, ...rows.map((r) => r.to));
  const pct = (x: number) => Math.round((1000 * x) / top) / 10;
  return rows.map((r) => ({
    ...r,
    leftPct: pct(r.from),
    widthPct: Math.round(10 * (pct(r.to) - pct(r.from))) / 10,
    meanPct: pct(r.mean),
  }));
}

export function bandText(b: Band): string {
  return `${min1(b.from)} to ${min1(b.to)} min, ${min1(b.mean)} on average`;
}

// Whether a cluster's export job fits the budget at this period.
export function budgetText(c: BandCluster, beta: number): string {
  const share = pct1(c.jobShare);
  if (c.jobShare <= beta) return `${share} of the time, inside the budget`;
  return `${share} of the time, over the budget until ${min1(c.minPeriodMinutes)} min`;
}

// How far the main trace's count is from the entries that really differ.
export function gapText(rateTimesAgeK: number, uniqueK: number): string {
  if (rateTimesAgeK === 0 || uniqueK === rateTimesAgeK) return "the same";
  if (uniqueK > rateTimesAgeK) {
    const times = uniqueK / rateTimesAgeK;
    return `${times >= 10 ? Math.round(times).toLocaleString("en-US") : min1(times)} times more`;
  }
  return `${Math.round((100 * (rateTimesAgeK - uniqueK)) / rateTimesAgeK)}% fewer`;
}

export function fleetSentence(fleet: BandFleet[], chosen: string): string {
  const by = Object.fromEntries(fleet.map((f) => [f.id, f]));
  const pick = by[chosen];
  if (!pick || !by.aligned) return "";
  const extra = pick.meanAgeMinutes - by.aligned.meanAgeMinutes;
  if (chosen === "aligned")
    return `An answer across all three clusters is ${min1(pick.meanAgeMinutes)} minutes old on average, the youngest any arrangement gives.`;
  return `An answer across all three clusters is ${min1(pick.meanAgeMinutes)} minutes old on average, ${min1(extra)} more than with the schedules aligned.`;
}
