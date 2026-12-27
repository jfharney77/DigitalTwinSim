// Pure helpers for the reorder-wait panel (DCI-293). The model runs in the
// backend (twinkit/spray.py); this file only picks a served case and lays
// out two small charts. Tested in spray.test.ts.

import type { SprayCase, SprayPolicy, SprayStep, SprayTimeout } from "./types";

export interface SprayChoice {
  policy: SprayPolicy;
  timeout: Exclude<SprayTimeout, "custom">;
  windowMax: number;
  pauseUs: number;
}

// The trace's own assumption: go-back-N, and a receiver told of a loss at once.
export const DEFAULT_CHOICE: SprayChoice = {
  policy: "gbn",
  timeout: "none",
  windowMax: 244,
  pauseUs: 0,
};

export function pickCase(step: SprayStep | undefined, choice: SprayChoice): SprayCase | null {
  if (!step || !step.sprayed) return null;
  const cap = choice.policy === "sr" ? choice.windowMax : 0;
  return (
    step.cases.find(
      (c) =>
        c.policy === choice.policy &&
        c.timeout === choice.timeout &&
        c.windowMax === cap &&
        c.pauseUs === choice.pauseUs,
    ) ?? null
  );
}

// #spray=sr-fixed-512-5 : policy, timeout, window cap, pause in µs.
export function choiceFromHash(hash: string): SprayChoice {
  const m = hash.match(/(?:^|[#&])spray=(gbn|sr)-(none|auto|fixed)(?:-(\d+))?(?:-([\d.]+))?/);
  if (!m) return DEFAULT_CHOICE;
  return {
    policy: m[1] as SprayPolicy,
    timeout: m[2] as SprayChoice["timeout"],
    windowMax: m[3] ? Number(m[3]) : DEFAULT_CHOICE.windowMax,
    pauseUs: m[4] ? Number(m[4]) : 0,
  };
}

export function choiceToHash(c: SprayChoice): string {
  return `spray=${c.policy}-${c.timeout}-${c.windowMax}-${c.pauseUs}`;
}

// P(skew > t): the queue's exponential tail plus the slow path's pauses.
export function skewTail(step: SprayStep, tUs: number, pauseUs: number): number {
  if (step.tailPrefactor === null || step.tailMeanUs === null) return 0;
  const queue = step.tailPrefactor * Math.exp(-tUs / step.tailMeanUs);
  const pause = step.pauseRateHz * Math.max(0, pauseUs - tUs) * 1e-6;
  return Math.min(1, queue + pause);
}

// Chart geometry: time on a log axis from 0.05 to 50 µs.
export const T_MIN_US = 0.05;
export const T_MAX_US = 50;

export function xLog(tUs: number, width: number): number {
  const t = Math.min(T_MAX_US, Math.max(T_MIN_US, tUs));
  return (Math.log10(t / T_MIN_US) / Math.log10(T_MAX_US / T_MIN_US)) * width;
}

// Probability on a log axis from 1 down to 1e-7.
export const P_FLOOR = 1e-7;

export function yLogP(p: number, height: number): number {
  const clamped = Math.min(1, Math.max(P_FLOOR, p));
  return (Math.log10(clamped) / Math.log10(P_FLOOR)) * height;
}

export function polyline(points: [number, number][]): string {
  return points.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
}

export function tailPoints(
  step: SprayStep,
  pauseUs: number,
  width: number,
  height: number,
  n = 48,
): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const t = T_MIN_US * Math.pow(T_MAX_US / T_MIN_US, i / n);
    out.push([xLog(t, width), yLogP(skewTail(step, t, pauseUs), height)]);
  }
  return out;
}

export type CurveKey = "gbn" | "sr244" | "sr512" | "sr1024";

export function curvePoints(
  step: SprayStep,
  key: CurveKey,
  width: number,
  height: number,
): [number, number][] {
  return step.curve.map((pt) => [xLog(pt.timeoutUs, width), (1 - pt[key]) * height]);
}

export function curveKey(choice: SprayChoice): CurveKey {
  return choice.policy === "gbn" ? "gbn" : (`sr${choice.windowMax}` as CurveKey);
}

// "11.858" -> "11.9 µs"; sub-microsecond waits keep two figures.
export function usLabel(us: number | null | undefined): string {
  if (us === null || us === undefined) return "—";
  if (us === 0) return "0 µs";
  if (us >= 100) return `${Math.round(us)} µs`;
  if (us >= 10) return `${us.toFixed(1)} µs`;
  return `${us.toFixed(2)} µs`;
}

export function percentLabel(share: number): string {
  const pct = share * 100;
  return pct >= 99.95 ? "100%" : pct >= 10 ? `${pct.toFixed(1)}%` : `${pct.toFixed(2)}%`;
}

// Which of the two costs the chosen policy pays more of, in words.
export function dominantLabel(c: SprayCase): string {
  if (c.dominant === "neither") return "neither: no loss to recover";
  if (c.policy === "gbn") {
    return c.dominant === "recovery"
      ? "the reorder wait, more than the resent window"
      : "the resent window, more than the reorder wait";
  }
  return c.dominant === "recovery"
    ? "waiting for the recovery, not bandwidth"
    : "bandwidth, not the wait";
}
