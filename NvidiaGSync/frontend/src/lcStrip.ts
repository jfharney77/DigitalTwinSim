// Pure helpers for the director-model strip (DCI-313). Every number is the
// backend's (app/lcresponse.py); this file only words and places them.
import type { LcFitCell, LcResponseModel } from "./types.ts";

export type LcMode = "plain" | "overdriven";

/** Milliseconds the way the table shows them: 118 ms, 9.6 ms, 2.1 ms. */
export function fmtMs(ms: number): string {
  return `${ms >= 20 ? ms.toFixed(0) : ms.toFixed(1)} ms`;
}

/** One cell of the grey-to-grey table; "" on the diagonal. */
export function cellText(
  model: Pick<LcResponseModel, "plain" | "overdriven">,
  mode: LcMode,
  start: number,
  end: number,
): string {
  if (start === end) return "";
  if (mode === "plain") {
    const row = model.plain.find((r) => r.start === start && r.end === end);
    return row ? fmtMs(row.ms) : "";
  }
  const row = model.overdriven.find((r) => r.start === start && r.end === end);
  if (!row) return "";
  if (row.lands) return "lands";
  const left = Math.abs(row.residualPercent);
  return `${left.toFixed(left < 10 ? 1 : 0)}% left`;
}

/** SVG polyline points for [ms, percent] samples. */
export function polyline(
  samples: number[][],
  x: (ms: number) => number,
  y: (percent: number) => number,
): string {
  return samples.map(([t, v]) => `${x(t).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
}

/** The sample nearest a time, as a percent of white. */
export function levelAt(samples: number[][], ms: number): number {
  return samples.reduce((a, b) => (Math.abs(b[0] - ms) < Math.abs(a[0] - ms) ? b : a))[1];
}

/** What one scan at the twin's ceiling rate can and cannot land. */
export function ceilingSummary(model: Pick<LcResponseModel, "ceiling" | "ceilingHz">): string {
  const landed = model.ceiling.filter((r) => r.lands).length;
  const fromBlack = model.ceiling.filter((r) => r.start === 0);
  const blackLanded = fromBlack.filter((r) => r.lands).length;
  const scan = (1000 / model.ceilingHz).toFixed(2);
  const black =
    blackLanded === 0
      ? `none of the ${fromBlack.length} from black does`
      : `${blackLanded} of the ${fromBlack.length} from black do`;
  return `In one ${scan} ms scan at ${model.ceilingHz} Hz, ${landed} of ${model.ceiling.length} rises land at the drive limit; ${black}.`;
}

/** One cell of the measured-matrix check: "model (measured)". */
export function fitCellText(cells: LcFitCell[], start: number, end: number): string {
  const c = cells.find((x) => x.start === start && x.end === end);
  return c ? `${c.fittedMs.toFixed(2)} (${c.measuredMs.toFixed(2)})` : "";
}
