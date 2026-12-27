// The hold-cost table (DCI-354) as text: sideways error in millimetres,
// lost gap in metres and seconds, and each as a share of the room it eats.
// The figures come from GET /api/holdcost; this only words them. Pure, so it
// is tested under Node.

export interface HoldCostRowLike {
  errorKind: "lateral" | "headway";
  errorMm: number;
  atBudgetMm: number;
  ofMm: number;
  share: number;
  shareAtBudget: number;
}

// Sideways error: two decimals under a millimetre, one above.
export function lateralText(mm: number): string {
  if (mm === 0) return "0 mm";
  return `${mm < 1 ? mm.toFixed(2) : mm.toFixed(1)} mm`;
}

// Lost gap: the distance, and the following time it is at this speed.
export function headwayText(mm: number, speedMps: number): string {
  const seconds = mm / 1000 / speedMps;
  return `${(mm / 1000).toFixed(1)} m, ${seconds.toFixed(2)} s`;
}

export function errorText(
  row: HoldCostRowLike,
  which: "hold" | "budget",
  speedMps: number,
): string {
  const mm = which === "hold" ? row.errorMm : row.atBudgetMm;
  return row.errorKind === "lateral" ? lateralText(mm) : headwayText(mm, speedMps);
}

export function percentText(share: number): string {
  if (share === 0) return "0%";
  const pct = share * 100;
  if (pct < 0.01) return "under 0.01%";
  return `${pct < 1 ? pct.toFixed(2) : pct.toFixed(0)}%`;
}

// What the share is a share of, in the row's own unit.
export function shareText(row: HoldCostRowLike, which: "hold" | "budget"): string {
  const share = which === "hold" ? row.share : row.shareAtBudget;
  const of =
    row.errorKind === "lateral"
      ? `the ${row.ofMm} mm beside the car`
      : `the ${(row.ofMm / 1000).toFixed(0)} m gap`;
  return `${percentText(share)} of ${of}`;
}

// The share as a bar length, 0 to 1. Linear, so the sideways rows are
// honestly too short to see beside the headway row.
export function barFraction(share: number): number {
  return Math.max(0, Math.min(1, share));
}
