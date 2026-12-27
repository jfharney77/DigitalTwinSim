// DCI-353: drawing helpers for the pacing page's two small line charts.
// Pure: numbers in, strings and numbers out. Every value drawn is the
// backend's; nothing here computes a result.

export interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

// The smallest "nice" axis top at or above the largest value: 1, 2 or 5
// times a power of ten.
export function niceMax(values: number[]): number {
  const top = Math.max(0, ...values);
  if (top <= 0) return 1;
  const power = Math.pow(10, Math.floor(Math.log10(top)));
  for (const k of [1, 2, 5, 10]) {
    if (k * power >= top) return k * power;
  }
  return 10 * power;
}

export function xAt(value: number, max: number, box: Box): number {
  return box.left + (max === 0 ? 0 : (value / max) * box.width);
}

export function yAt(value: number, max: number, box: Box): number {
  return box.top + box.height - (max === 0 ? 0 : (value / max) * box.height);
}

// An SVG path through the points, in the order given.
export function linePath(
  points: { x: number; y: number }[],
  xMax: number,
  yMax: number,
  box: Box,
): string {
  return points
    .map(
      (p, i) =>
        `${i === 0 ? "M" : "L"}${xAt(p.x, xMax, box).toFixed(2)} ${yAt(p.y, yMax, box).toFixed(2)}`,
    )
    .join(" ");
}

// Evenly spaced tick values from 0 to max, inclusive.
export function ticks(max: number, count: number): number[] {
  return Array.from({ length: count + 1 }, (_, i) =>
    Number(((max * i) / count).toPrecision(12)),
  );
}

// "none" for zero, one decimal otherwise: 0.1339 -> "13.4%".
export function fmtShare(share: number): string {
  return share === 0 ? "none" : `${(share * 100).toFixed(1)}%`;
}

// "33.03 (35.09)": variable refresh, then fixed refresh in brackets.
export function fmtPair(vrr: number, fixed: number, digits = 2): string {
  return `${vrr.toFixed(digits)} (${fixed.toFixed(digits)})`;
}

// "+24.4%" / "-4.6%" / "0.0%".
export function fmtDifference(d: number): string {
  const pct = d * 100;
  const text = Math.abs(pct).toFixed(1);
  if (text === "0.0") return "0.0%";
  return `${pct > 0 ? "+" : "-"}${text}%`;
}

// A millisecond figure with at least two decimals: 8.9 -> "8.90",
// 1.803 -> "1.803".
export function fmtMs(value: number): string {
  const text = String(value);
  const decimals = text.includes(".") ? text.split(".")[1].length : 0;
  return decimals >= 2 ? text : value.toFixed(2);
}
