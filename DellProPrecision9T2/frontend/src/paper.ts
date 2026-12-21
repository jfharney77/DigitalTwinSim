// The arithmetic behind the watt bars: a build's processor, cards and
// allowance laid end to end on one watt axis, with the supply's rating as a
// line. Pure, so `npm test` checks it without a browser. Every watt figure
// comes from the trace or the tables the backend serves; nothing is added
// or subtracted here except the difference from the rating.

export const AXIS_MAX_W = 1700;

export type PartKey = "cpu" | "gpu" | "rest";

export interface Parts {
  cpu: number;
  gpu: number;
  rest: number;
}

export interface Segment {
  key: PartKey;
  watts: number;
  x: number;
  width: number;
}

export interface WattBar {
  segments: Segment[];
  total: number;
  // x of the end of the last segment and of the rating line.
  peakX: number;
  limitX: number;
  // The stretch past the rating, or the unused stretch before it.
  over: { x: number; width: number; watts: number } | null;
  spare: { x: number; width: number; watts: number } | null;
}

const ORDER: PartKey[] = ["cpu", "gpu", "rest"];

export function scale(width: number, pad = 4, axisMax = AXIS_MAX_W) {
  return (watts: number) => pad + (watts / axisMax) * (width - 2 * pad);
}

export function wattBar(
  parts: Parts,
  ratingWatts: number,
  width: number,
  pad = 4,
  axisMax = AXIS_MAX_W,
): WattBar {
  const x = scale(width, pad, axisMax);
  let sum = 0;
  const segments = ORDER.map((key) => {
    const from = sum;
    sum += parts[key];
    return { key, watts: parts[key], x: x(from), width: x(sum) - x(from) };
  });
  const peakX = x(sum);
  const limitX = x(ratingWatts);
  const diff = sum - ratingWatts;
  return {
    segments,
    total: sum,
    peakX,
    limitX,
    over: diff > 0 ? { x: limitX, width: peakX - limitX, watts: diff } : null,
    spare: diff < 0 ? { x: peakX, width: limitX - peakX, watts: -diff } : null,
  };
}

const n = (v: number) => v.toLocaleString("en-US");

// "90 W over" or "510 W spare"; a sum that lands on the rating has neither.
export function verdict(totalWatts: number, ratingWatts: number): string {
  const diff = totalWatts - ratingWatts;
  if (diff > 0) return `${n(diff)} W over`;
  if (diff < 0) return `${n(-diff)} W spare`;
  return "no margin";
}

// What the rating leaves for everything else once the processor and the
// cards have their listed watts: the result without the twin's estimate.
export function restRoom(parts: Parts, ratingWatts: number): number {
  return ratingWatts - parts.cpu - parts.gpu;
}
