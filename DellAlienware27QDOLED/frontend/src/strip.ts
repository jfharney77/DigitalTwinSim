// The two pixel strips at the bottom of the map. Pure: every length comes
// from the trace (backend/app/detail.py works out the movement per frame) and
// from the strip's own pitch (anatomy.py, Dell's figure); this only turns
// millimetres into map units and the state into the words the drawing shows.

// Map units drawn for one millimetre of glass, the same on both strips.
export const UNITS_PER_MM = 28;
// The left part of a strip holds its name and its reading; the ruled part
// starts after it and stops short of the right edge.
export const LABEL_W = 24;
export const END_PAD = 1;

export type Limit = "pixel" | "motion" | "both";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface StripGeometry {
  // Where the ruled part starts and how wide it is, map units.
  x0: number;
  ruledW: number;
  // One pixel, map units, and how many whole pixels the ruled part shows.
  cellW: number;
  cells: number;
  // The movement in one frame, map units, cut off at the ruled part's end.
  barW: number;
  barCut: boolean;
}

export function stripGeometry(box: Box, pitchMm: number, motionMm: number): StripGeometry {
  const x0 = box.x + LABEL_W;
  const ruledW = Math.max(0, box.w - LABEL_W - END_PAD);
  const cellW = pitchMm * UNITS_PER_MM;
  const cells = cellW > 0 ? Math.floor(ruledW / cellW + 1e-9) : 0;
  const want = Math.max(0, motionMm) * UNITS_PER_MM;
  return { x0, ruledW, cellW, cells, barW: Math.min(want, ruledW), barCut: want > ruledW + 1e-9 };
}

// How many millimetres of glass the ruled part of a strip spans.
export function ruledMm(box: Box): number {
  return Math.max(0, box.w - LABEL_W - END_PAD) / UNITS_PER_MM;
}

// 0.153 -> "0.153", 0.2292 -> "0.229", 2.448 -> "2.448", 2.5 -> "2.500".
export function mm(value: number): string {
  return value.toFixed(3);
}

export function limitWords(limit: Limit): string {
  if (limit === "motion") return "set by movement";
  if (limit === "both") return "pixel and movement equal";
  return "set by the pixel";
}

// The line under a strip's name, e.g. "0.188 mm, set by movement".
export function reading(detailMm: number, limit: Limit): string {
  return `${mm(detailMm)} mm, ${limitWords(limit)}`;
}

export function winnerWords(winner: string): string {
  if (winner === "aw2725q") return "The AW2725Q (4K, 240 Hz) shows the finer detail";
  if (winner === "aw2725d") return "The AW2725D (QHD, 280 Hz) shows the finer detail";
  return "The two monitors show the same finest detail";
}

// One sentence for a screen reader and for the line under the map.
export function panSentence(
  speedMmS: number,
  q: { detailMm: number; limit: Limit },
  d: { detailMm: number; limit: Limit },
  winner: string,
): string {
  const speed = speedMmS === 0 ? "Standing still" : `At ${Number(speedMmS.toFixed(1))} mm a second`;
  return (
    `${speed}: AW2725Q ${reading(q.detailMm, q.limit)}; ` +
    `AW2725D ${reading(d.detailMm, d.limit)}. ${winnerWords(winner)}.`
  );
}
