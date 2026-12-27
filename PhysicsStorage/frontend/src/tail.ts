// DCI-070: p99 from the queue, for drawing. A line-for-line port of
// backend/app/tail.py (the derivation is in that file's docstring), kept
// equal to it by test/tail.test.ts against frames the backend saves
// (test/fixtures/tail.json, backend/tests/test_tail.py). The engine computes
// every p99 the page reports; this file exists so the curve under the dot can
// be drawn for every load, not only the hour's.
//
// Pure: no React, no DOM.

/** ln 100: p99 over the mean for exponential service, at every load. */
export const LN100 = Math.log(100);
/** Below this c² the service time is treated as constant (as tail.py does). */
export const SCV_FLOOR = 1e-4;

export type QueueTail = "fixed" | "pk";

/** How the scenario asks for p99: the model, and the c² in force. */
export interface TailModel {
  mode: QueueTail;
  /** Service-time variability c², 0 to 1. */
  scv: number;
  /** p99 over the mean under "fixed" (the p99_multiplier constant). */
  fixedMultiplier: number;
}

function check(rho: number, scv: number): void {
  if (!(rho >= 0 && rho < 1)) throw new RangeError(`rho must be in [0, 1), got ${rho}`);
  if (!(scv >= 0 && scv <= 1)) throw new RangeError(`scv must be in [0, 1], got ${scv}`);
}

/** Mean response over mean service: 1 + ρ(1 + c²) / (2(1 − ρ)). */
export function queueFactor(rho: number, scv: number): number {
  check(rho, scv);
  return 1 + (rho * (1 + scv)) / (2 * (1 - rho));
}

export function meanResponse(service: number, rho: number, scv: number): number {
  return service * queueFactor(rho, scv);
}

/** θ: the rate of the exponential a wait follows when there is one. */
export function waitRate(service: number, rho: number, scv: number): number {
  check(rho, scv);
  return (2 * (1 - rho)) / (service * (1 + scv));
}

/** ln Γ(x), Lanczos (g = 7, n = 9): about 15 significant figures for x > 0. */
export function lgamma(x: number): number {
  const c = [
    0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
    -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6,
    1.5056327351493116e-7,
  ];
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - lgamma(1 - x);
  const z = x - 1;
  let a = c[0];
  const t = z + 7.5;
  for (let i = 1; i < 9; i++) a += c[i] / (z + i);
  return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(t) - t + Math.log(a);
}

/** Regularised lower incomplete gamma P(a, x): series, then continued fraction. */
export function gammaP(a: number, x: number): number {
  if (a <= 0) throw new RangeError("a must be positive");
  if (x <= 0) return 0;
  const front = Math.exp(a * Math.log(x) - x - lgamma(a));
  if (x < a + 1) {
    let term = 1 / a;
    let total = term;
    let n = a;
    for (let i = 0; i < 10000; i++) {
      n += 1;
      term *= x / n;
      total += term;
      if (Math.abs(term) < Math.abs(total) * 1e-16) break;
    }
    return Math.min(1, total * front);
  }
  const tiny = 1e-300;
  let b = x + 1 - a;
  let c = 1 / tiny;
  let d = 1 / b;
  let h = d;
  for (let i = 1; i < 10000; i++) {
    const an = -i * (i - a);
    b += 2;
    d = an * d + b;
    if (Math.abs(d) < tiny) d = tiny;
    c = b + an / c;
    if (Math.abs(c) < tiny) c = tiny;
    d = 1 / d;
    const delta = d * c;
    h *= delta;
    if (Math.abs(delta - 1) < 1e-16) break;
  }
  return Math.max(0, 1 - front * h);
}

/** P(S + W > t) for the queue in tail.py. */
export function survival(t: number, service: number, rho: number, scv: number): number {
  check(rho, scv);
  if (t < 0) return 1;
  const theta = waitRate(service, rho, scv);
  if (scv < SCV_FLOOR) return t < service ? 1 : rho * Math.exp(-theta * (t - service));
  if (scv === 1) return Math.exp((-t * (1 - rho)) / service);
  const k = 1 / scv;
  const b = service * scv;
  const sTail = 1 - gammaP(k, t / b);
  if (rho === 0) return sTail;
  const tilt = 1 - b * theta;
  const conv = rho * Math.exp(-theta * t - k * Math.log(tilt)) * gammaP(k, (t * tilt) / b);
  return Math.min(1, sTail + conv);
}

/** 99th percentile of S + W: closed form at c² 0 and 1, bisection between. */
export function p99Response(service: number, rho: number, scv: number): number {
  check(rho, scv);
  if (scv === 1) return (LN100 * service) / (1 - rho);
  if (scv < SCV_FLOOR) {
    return rho <= 0.01 ? service : service + Math.log(100 * rho) / waitRate(service, rho, scv);
  }
  let lo = 0;
  let hi = service;
  for (let i = 0; i < 200 && survival(hi, service, rho, scv) > 0.01; i++) {
    lo = hi;
    hi *= 2;
  }
  for (let i = 0; i < 200; i++) {
    const mid = 0.5 * (lo + hi);
    if (survival(mid, service, rho, scv) <= 0.01) hi = mid;
    else lo = mid;
    if (hi - lo <= 1e-13 * hi) break;
  }
  return hi;
}

/** p99 of the queue alone over its mean; independent of the service time. */
export function p99OverMean(rho: number, scv: number): number {
  return p99Response(1, rho, scv) / meanResponse(1, rho, scv);
}

/** p99 over the mean at utilisation `rho` under a tail model. */
export function tailRatio(model: TailModel, rho: number): number {
  return model.mode === "pk" ? p99OverMean(rho, model.scv) : model.fixedMultiplier;
}

// --- The ratio chart: p99 / mean against utilisation -------------------------

/** Samples along each curve of the ratio chart. */
export const RATIO_SAMPLES = 99;
/** The chart's y range: 1 (p99 equals the mean) to 5 (above ln 100). */
export const RATIO_Y: readonly [number, number] = [1, 5];

export interface RatioPoint {
  rho: number;
  ratio: number;
}

/** p99 / mean for c² = `scv` from idle to the clamp. */
export function ratioCurve(scv: number, clamp: number, n = RATIO_SAMPLES): RatioPoint[] {
  const out: RatioPoint[] = [];
  for (let i = 0; i < n; i++) {
    const rho = (clamp * i) / (n - 1);
    out.push({ rho, ratio: p99OverMean(rho, scv) });
  }
  return out;
}

/** The fields of a tick the tail drawing reads. */
export interface TailTick {
  online: boolean;
  iopsCapacityK: number;
  iopsDemandK: number;
  latencyMs: number;
  p99Ms: number;
  serviceMs: number;
  queueFactor: number;
  rebuildFactor: number;
  addedMs: number;
  rhoClamp: number;
}

/** Utilisation the queue sees this tick: demand over ceiling, clamped. */
export function tickRho(s: TailTick): number {
  if (!s.online) return 0;
  const rho = s.iopsCapacityK > 0 ? s.iopsDemandK / s.iopsCapacityK : Number.POSITIVE_INFINITY;
  return Math.max(0, Math.min(rho, s.rhoClamp));
}

/** This tick on the ratio chart: (ρ, p99 / mean) as the engine reported them. */
export function ratioDot(s: TailTick | null): RatioPoint | null {
  if (!s || !s.online || s.latencyMs <= 0) return null;
  return { rho: tickRho(s), ratio: s.p99Ms / s.latencyMs };
}

/** True when something is added to the queue's latency this tick (an SRDF
 *  round trip, a failover blip), so the dot is not on the queue's own curve. */
export function hasAdded(s: TailTick): boolean {
  return s.addedMs >= 0.0005;
}

function f2(v: number): string {
  return v.toFixed(2);
}

function f3(v: number): string {
  return String(Number(v.toFixed(3)));
}

/**
 * The arithmetic of this tick's p99 on one line.
 *   fixed:  "3 × 0.24 ms = 0.72 ms"
 *   pk c²=1: "ln 100 × 0.24 ms = 1.105 ms (4.61 × the mean)"
 *   pk c²=0: "0.06 + ln(100 × 0.75) × 0.06 / (2 × 0.25) = 0.578 ms (3.21 × the mean)"
 */
export function tailCaption(s: TailTick | null, model: TailModel): string {
  if (!s) return "";
  if (!s.online) return "offline: no I/O is served";
  if (model.mode === "fixed") {
    return `${f3(model.fixedMultiplier)} × ${f3(s.latencyMs)} ms = ${f3(s.p99Ms)} ms`;
  }
  const rho = tickRho(s);
  const base = s.serviceMs * s.rebuildFactor;
  const times = `(${f2(s.p99Ms / s.latencyMs)} × the mean)`;
  if (hasAdded(s)) {
    return `p99 ${f3(s.p99Ms)} ms ${times}: ${f3(s.addedMs)} ms is added outside the queue, so this hour is off the curve`;
  }
  if (model.scv === 1) return `ln 100 × ${f3(s.latencyMs)} ms = ${f3(s.p99Ms)} ms ${times}`;
  if (model.scv < SCV_FLOOR) {
    if (rho <= 0.01) return `under 1% of requests wait, so p99 is the service time: ${f3(s.p99Ms)} ms ${times}`;
    return (
      `${f3(base)} + ln(100 × ${f2(rho)}) × ${f3(base)} / (2 × ${f2(1 - rho)}) = ` +
      `${f3(s.p99Ms)} ms ${times}`
    );
  }
  return `p99 ${f3(s.p99Ms)} ms at ρ ${f2(rho)}, c² ${f2(model.scv)} ${times}`;
}
