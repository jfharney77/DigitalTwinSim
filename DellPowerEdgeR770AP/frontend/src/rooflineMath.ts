// The roofline chart's arithmetic (TI-111): plain functions, no React, so
// `npm test` can check them against the backend's figures. The roofs' inputs
// (cores, clock, bandwidth) come from app/memory.py over the API; this module
// only evaluates them at an intensity and places them on two log axes.
import type { RoofLine } from "./types.ts";

/** The chart's box, in viewBox units, and its two log domains. */
export const CHART = {
  width: 760,
  height: 440,
  left: 76,
  right: 736,
  top: 20,
  bottom: 380,
  minI: 0.01,
  maxI: 100,
  minG: 1,
  maxG: 10000,
} as const;

const logFraction = (v: number, lo: number, hi: number) =>
  (Math.log10(v) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo));

/** x of an arithmetic intensity, FLOP per byte. */
export function xAt(intensity: number): number {
  return CHART.left + logFraction(intensity, CHART.minI, CHART.maxI) * (CHART.right - CHART.left);
}

/** y of a rate, GFLOP/s. */
export function yAt(gflops: number): number {
  return CHART.bottom - logFraction(gflops, CHART.minG, CHART.maxG) * (CHART.bottom - CHART.top);
}

export function peakGflops(roof: RoofLine, clockGhz: number = roof.clockGhz): number {
  return roof.cores * clockGhz * roof.flopPerCycle;
}

export function roofGflops(roof: RoofLine, intensity: number, clockGhz: number = roof.clockGhz): number {
  return Math.min(peakGflops(roof, clockGhz), intensity * roof.sustainedGbps);
}

/** The intensity where the slope turns into the flat. */
export function ridge(roof: RoofLine, clockGhz: number = roof.clockGhz): number {
  return peakGflops(roof, clockGhz) / roof.sustainedGbps;
}

/** AP socket over R770 socket at one intensity; the R770's clock may differ. */
export function socketRatio(
  ap: RoofLine,
  r770: RoofLine,
  intensity: number,
  r770ClockGhz: number = r770.clockGhz,
): number {
  return roofGflops(ap, intensity) / roofGflops(r770, intensity, r770ClockGhz);
}

/** The roof as an SVG path: up the slope to the ridge, then flat. */
export function roofPath(roof: RoofLine, clockGhz: number = roof.clockGhz): string {
  const knee = Math.min(Math.max(ridge(roof, clockGhz), CHART.minI), CHART.maxI);
  const points = [CHART.minI, knee, CHART.maxI].map(
    (i) => `${xAt(i).toFixed(2)} ${yAt(roofGflops(roof, i, clockGhz)).toFixed(2)}`,
  );
  return `M ${points.join(" L ")}`;
}

/** The intensity slider runs over the exponent, -2 to 2. */
export function intensityOf(exponent: number): number {
  return 10 ** exponent;
}

export function formatIntensity(i: number): string {
  return i < 1 ? i.toFixed(3) : i < 10 ? i.toFixed(2) : i.toFixed(1);
}

/** Which part of each roof a kernel at this intensity runs against. */
export function boundBy(ap: RoofLine, r770: RoofLine, intensity: number, r770ClockGhz: number): string {
  const a = intensity < ridge(ap);
  const b = intensity < ridge(r770, r770ClockGhz);
  if (a && b) return "both sockets are limited by memory";
  if (!a && !b) return "both sockets are limited by arithmetic";
  return a
    ? "the AP is limited by memory, the R770 by arithmetic"
    : "the AP is limited by arithmetic, the R770 by memory";
}
