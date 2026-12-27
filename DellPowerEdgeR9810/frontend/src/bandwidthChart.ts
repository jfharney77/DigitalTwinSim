// Geometry and wording for the bandwidth panel (DCI-385). Pure: every number
// comes from GET /api/bandwidth; nothing here does the model's arithmetic.
import type { BandwidthMachine, BandwidthPoint, BandwidthSaturation } from "./types";

export interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export interface Bar {
  // Lengths on a track `width` long, scaled to the larger machine's peak.
  peak: number;
  sustained: number;
  demand: number;
  // Demand past the sustained ceiling is drawn to the ceiling and flagged.
  over: boolean;
}

export function bar(
  machine: BandwidthMachine,
  demandGbs: number,
  maxPeakGbs: number,
  width: number,
): Bar {
  const scale = width / maxPeakGbs;
  const over = demandGbs > machine.sustainedGbs;
  return {
    peak: machine.peakGbs * scale,
    sustained: machine.sustainedGbs * scale,
    demand: Math.min(demandGbs, machine.sustainedGbs) * scale,
    over,
  };
}

export interface Scale {
  x: (percent: number) => number;
  y: (ns: number) => number;
  yTicks: number[];
  xTicks: number[];
}

export function scale(curve: BandwidthPoint[], box: Box): Scale {
  const maxX = curve[curve.length - 1].utilisationPercent;
  const lo = Math.floor(curve[0].latencyNs / 50) * 50;
  const hi = Math.ceil(curve[curve.length - 1].latencyNs / 50) * 50;
  const yTicks: number[] = [];
  for (let t = lo; t <= hi; t += 50) yTicks.push(t);
  const xTicks: number[] = [];
  for (let t = 0; t <= maxX; t += 15) xTicks.push(t);
  return {
    x: (p) => box.left + (p / maxX) * (box.right - box.left),
    y: (ns) => box.bottom - ((ns - lo) / (hi - lo)) * (box.bottom - box.top),
    yTicks,
    xTicks,
  };
}

export function polyline(curve: BandwidthPoint[], s: Scale): string {
  return curve
    .map((p) => `${s.x(p.utilisationPercent).toFixed(1)},${s.y(p.latencyNs).toFixed(1)}`)
    .join(" ");
}

export function gbs(value: number): string {
  return `${value.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} GB/s`;
}

export function percent(utilisation: number): string {
  // Half up, so 62.5% reads 63% as the prose has it.
  return `${Math.floor(utilisation * 100 + 0.5)}%`;
}

// Load against the sustained ceiling, from the unrounded peak (the served
// sustainedGbs is rounded to a tenth, which would turn 62.5% into 62%).
export function load(machine: BandwidthMachine, demandGbs: number, etaPercent: number): number {
  return demandGbs / ((machine.peakGbs * etaPercent) / 100);
}

export function saturationSentence(s: BandwidthSaturation, accessesPerThreadM: number): string {
  const head = `Loading the R9810's memory to ${s.targetPercent}% of its sustained ceiling takes ${gbs(s.demandGbs)}, which is ${s.threadsNeeded} threads at ${accessesPerThreadM} M accesses a second each.`;
  if (s.reachable) return `${head} Its ${s.cores} cores can run that many.`;
  return `${head} It has ${s.cores} cores and one thread a core, so no thread count at this rate fills it. Every core would have to make ${s.accessesPerCoreMToTarget} M accesses a second, ${s.rateMultiple} times the trace's rate.`;
}

export function describe(
  machines: BandwidthMachine[],
  demandGbs: number,
  etaPercent: number,
): string {
  return machines
    .map(
      (m) =>
        `${m.label}: peak ${gbs(m.peakGbs)}, ${m.perCoreGbs.toFixed(2)} GB/s a core, ` +
        (demandGbs > 0
          ? `workload ${gbs(demandGbs)}, ${percent(load(m, demandGbs, etaPercent))} of the estimated sustained ceiling`
          : "no workload traffic at this step"),
    )
    .join(". ");
}
