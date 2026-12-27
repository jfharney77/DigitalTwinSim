// DCI-389: geometry and wording for the two-breaker band strip. Pure, so it
// is tested under node (test/coordStrip.test.ts) against
// test/fixtures/coordination.json, which the backend keeps current.
//
// The axis is logarithmic in amps: a breaker's instantaneous band is a
// multiple of its rating, so on a log axis every band of one curve type is
// the same width and a bigger breaker is the same shape moved right.
import type { Coordination, CoordinationDevice } from "./types";

export const AXIS_MIN_A = 30;
export const AXIS_MAX_A = 3000;
export const TICKS_A = [50, 100, 200, 500, 1000, 2000];

export function ampsToX(amps: number, width: number): number {
  const a = Math.min(AXIS_MAX_A, Math.max(AXIS_MIN_A, amps));
  return (
    (width * Math.log(a / AXIS_MIN_A)) / Math.log(AXIS_MAX_A / AXIS_MIN_A)
  );
}

export interface StripRow {
  name: string; // "C16"
  role: "phase" | "feed";
  mayX: number; // the band starts: it may trip from here
  sureX: number; // the band ends: it is sure to trip from here
  mayAmps: number;
  sureAmps: number;
}

export interface Strip {
  rows: StripRow[];
  needleX: number; // the fault current at this source and cord
  needleAmps: number;
  limitX: number | null; // selective to the left of this
  ticks: { x: number; label: string }[];
}

function row(d: CoordinationDevice, role: StripRow["role"], width: number): StripRow {
  return {
    name: d.name,
    role,
    mayX: ampsToX(d.mayAmps, width),
    sureX: ampsToX(d.sureAmps, width),
    mayAmps: d.mayAmps,
    sureAmps: d.sureAmps,
  };
}

export function strip(c: Coordination, width: number): Strip {
  const rows = [row(c.branch, "phase", width)];
  if (c.feed) rows.push(row(c.feed, "feed", width));
  return {
    rows,
    needleX: ampsToX(c.prospectiveFaultAmps, width),
    needleAmps: c.prospectiveFaultAmps,
    limitX: c.limitAmps == null ? null : ampsToX(c.limitAmps, width),
    ticks: TICKS_A.map((a) => ({
      x: ampsToX(a, width),
      label: a >= 1000 ? `${a / 1000} kA` : `${a} A`,
    })),
  };
}

// Where a current falls against one breaker's band. Mirrors
// coordination.trip in the backend.
export function tripLevel(d: CoordinationDevice, amps: number): "no" | "may" | "sure" {
  return amps >= d.sureAmps ? "sure" : amps >= d.mayAmps ? "may" : "no";
}

const WORD = { no: "does not trip instantly", may: "may trip", sure: "is sure to trip" };

// One sentence for the strip: what a short would do at this source and cord.
export function verdict(c: Coordination): string {
  const amps = `${Math.round(c.prospectiveFaultAmps)} A`;
  const b = tripLevel(c.branch, c.prospectiveFaultAmps);
  if (!c.feed || c.limitAmps == null) {
    return `A short draws about ${amps}. The ${c.branch.name} phase breaker ${WORD[b]}; no feed breaker is modelled.`;
  }
  const f = tripLevel(c.feed, c.prospectiveFaultAmps);
  const limit = `${Math.round(c.limitAmps)} A`;
  if (f === "no" && b === "no") {
    return `A short draws about ${amps}, under the ${Math.round(c.branch.mayAmps)} A where the ${c.branch.name} phase breaker's band starts. Neither trips instantly; the phase breaker's slower thermal release clears it.`;
  }
  if (f === "no") {
    return `A short draws about ${amps}, under the ${limit} where the ${c.feed.name} feed breaker's band starts. Only the phase breaker opens: one phase goes dark.`;
  }
  if (f === "may") {
    return `A short draws about ${amps}, inside the ${c.feed.name} feed breaker's band (${limit} to ${Math.round(c.feed.sureAmps)} A). It may trip. The twin plays the worse case: the whole PDU goes dark.`;
  }
  return `A short draws about ${amps}, past the ${Math.round(c.feed.sureAmps)} A where the ${c.feed.name} feed breaker is sure to trip. Both open: the whole PDU goes dark.`;
}

// For screen readers: the drawing in words.
export function describe(c: Coordination): string {
  const band = (d: CoordinationDevice) =>
    `${d.name} may trip from ${Math.round(d.mayAmps)} A and is sure to at ${Math.round(d.sureAmps)} A`;
  const parts = [`Phase breaker ${band(c.branch)}.`];
  if (c.feed) parts.push(`Feed breaker ${band(c.feed)}.`);
  parts.push(verdict(c));
  return parts.join(" ");
}
