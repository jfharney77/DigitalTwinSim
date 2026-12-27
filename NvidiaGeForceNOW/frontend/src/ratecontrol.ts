// The rate controller's frame loop (DCI-308), a line-for-line copy of
// backend/app/ratecontrol.py's run_controller in whole numbers, so the page
// can rerun the ladder for the reader's settings with no request. Jitter is
// off here; the tables that need it come from the backend.
// backend/tests/test_frontend_fixture.py saves the backend's answers for 216
// settings and test/ratecontrol.test.ts holds this file to them.

export type ClimbKind = "none" | "bound" | "ratio" | "jump";

export interface LadderPolicy {
  kind: ClimbKind;
  stepPct: number;
  quiet: boolean;
  dwellUs: number;
}

export interface LadderConstants {
  fps: number;
  slackUs: number;
  quietUs: number;
  rateMaxBps: number;
  rateFloorBps: number;
  rateQuantumBps: number;
}

export interface LadderSettings {
  thresholdUs: number;
  backoffPct: number;
  lagUs: number;
}

export interface CapacitySegment {
  frame: number;
  capacityBps: number;
}

export interface RateChange {
  frame: number; // the last frame sent at the old rate; -1 for the start
  rateBps: number;
  event: "start" | "backoff" | "step";
}

export interface LadderResult {
  late: number;
  lateFrames: number[];
  changes: RateChange[];
  meanRateBps: number;
  peakUs: number;
  backoffs: number;
  steps: number;
}

const US = 1_000_000;
const div = (a: number, b: number) => Math.floor(a / b);

export function lagFrames(lagUs: number, fps: number): number {
  return div(2 * lagUs * fps + US, 2 * US);
}

export function dwellFrames(policy: LadderPolicy, lag: number, fps: number): number {
  const asked = lagFrames(policy.dwellUs, fps);
  return policy.kind === "bound"
    ? Math.max(asked, Math.ceil((5 * lag) / 2), lag + 2)
    : Math.max(asked, lag + 2);
}

// The largest overshoot of the capacity one step may make with no late
// frame, in parts per million: (slack - threshold) / ((lag + 2) frames).
export function boundPpm(thresholdUs: number, lag: number, slackUs: number, fps: number): number {
  return Math.max(0, div((slackUs - thresholdUs) * fps, lag + 2));
}

// The largest share of the bound a step may take with no late frame, allowing
// for the overshoot the quiet test cannot see (spec_ratecontrol.md).
export function safeMargin(
  thresholdUs: number,
  lag: number,
  dwell: number,
  quietUs: number,
  slackUs: number,
  fps: number,
): number {
  const bound = boundPpm(thresholdUs, lag, slackUs, fps) / US;
  if (bound === 0) return 0;
  const unseen = (2 * quietUs * fps) / ((dwell - lag - 1) * US);
  return ((1 + bound) / (1 + unseen) - 1) / bound;
}

export function capacityAt(segments: CapacitySegment[], frame: number): number {
  let cap = segments[0].capacityBps;
  for (const s of segments) if (s.frame <= frame) cap = s.capacityBps;
  return cap;
}

export function runLadder(
  capacity: CapacitySegment[],
  frames: number,
  startRateBps: number,
  k: LadderConstants,
  policy: LadderPolicy,
  s: LadderSettings,
): LadderResult {
  const lag = lagFrames(s.lagUs, k.fps);
  const dwell = dwellFrames(policy, lag, k.fps);
  const span = dwell - lag;
  const stepPpm = div(policy.stepPct * boundPpm(s.thresholdUs, lag, k.slackUs, k.fps), 100);
  const q = k.rateQuantumBps;
  let backlog = 0;
  let rate = startRateBps;
  let changed = -1;
  let peak = 0;
  let rateSum = 0;
  const waits: number[] = [];
  const delivered: number[] = [];
  const lateFrames: number[] = [];
  const changes: RateChange[] = [{ frame: -1, rateBps: rate, event: "start" }];
  for (let n = 0; n < frames; n++) {
    const cap = capacityAt(capacity, n);
    const drain = div(cap, k.fps);
    const bits = div(rate, k.fps);
    if (backlog * US > k.slackUs * cap) lateFrames.push(n);
    const wait = div(backlog * US, cap);
    peak = Math.max(peak, wait);
    waits.push(wait);
    delivered.push(Math.min(backlog + bits, drain) * k.fps);
    rateSum += rate;
    backlog = Math.max(0, backlog + bits - drain);

    const seen = n - lag;
    if (seen < 0) continue;
    if (waits[seen] > s.thresholdUs) {
      const down = Math.max(k.rateFloorBps, div(div(delivered[seen] * s.backoffPct, 100), q) * q);
      if (down < rate) {
        rate = down;
        changed = n;
        changes.push({ frame: n, rateBps: rate, event: "backoff" });
      }
    } else if (policy.kind !== "none" && rate < k.rateMaxBps && n - changed >= dwell) {
      if (policy.quiet) {
        let sum = 0;
        for (let i = seen - span + 1; i <= seen; i++) sum += waits[i];
        if (sum > k.quietUs * span) continue;
      }
      let up =
        policy.kind === "jump"
          ? k.rateMaxBps
          : policy.kind === "ratio"
            ? rate + div(rate * policy.stepPct, 100)
            : rate + div(rate * stepPpm, US);
      up = Math.min(k.rateMaxBps, div(up, q) * q);
      if (up > rate) {
        rate = up;
        changed = n;
        changes.push({ frame: n, rateBps: rate, event: "step" });
      }
    }
  }
  return {
    late: lateFrames.length,
    lateFrames,
    changes,
    meanRateBps: div(rateSum, frames),
    peakUs: peak,
    backoffs: changes.filter((c) => c.event === "backoff").length,
    steps: changes.filter((c) => c.event === "step").length,
  };
}

// ---- Drawing ---------------------------------------------------------------

export interface LadderBox {
  x0: number;
  x1: number;
  y0: number; // top of the plot
  y1: number; // bottom of the plot
  maxBps: number; // the rate at the top; a capacity above it is drawn at the top
}

export function xOf(frame: number, frames: number, box: LadderBox): number {
  return box.x0 + ((box.x1 - box.x0) * frame) / frames;
}

export function yOf(bps: number, box: LadderBox): number {
  const clipped = Math.min(Math.max(bps, 0), box.maxBps);
  return box.y1 - ((box.y1 - box.y0) * clipped) / box.maxBps;
}

const f1 = (v: number) => v.toFixed(1);

// The rate as a staircase: a change recorded at frame n takes effect at
// frame n + 1.
export function ratePath(changes: RateChange[], frames: number, box: LadderBox): string {
  let d = "";
  changes.forEach((c, i) => {
    const x = xOf(c.frame + 1, frames, box);
    const y = yOf(c.rateBps, box);
    d += i === 0 ? `M${f1(x)} ${f1(y)}` : `H${f1(x)}V${f1(y)}`;
  });
  return `${d}H${f1(box.x1)}`;
}

// What the path can carry, as a filled area under its capacity.
export function capacityPath(segments: CapacitySegment[], frames: number, box: LadderBox): string {
  let d = `M${f1(box.x0)} ${f1(box.y1)}`;
  segments.forEach((s) => {
    d += `H${f1(xOf(s.frame, frames, box))}V${f1(yOf(s.capacityBps, box))}`;
  });
  return `${d}H${f1(box.x1)}V${f1(box.y1)}Z`;
}

// The mean bitrate over frames [from, to), from the changes alone.
export function meanRateBetween(changes: RateChange[], from: number, to: number): number {
  let sum = 0;
  changes.forEach((c, i) => {
    const start = Math.max(from, c.frame + 1);
    const end = Math.min(to, i + 1 < changes.length ? changes[i + 1].frame + 1 : to);
    if (end > start) sum += c.rateBps * (end - start);
  });
  return to > from ? sum / (to - from) : 0;
}

// Late frames as runs of consecutive frames, so a burst is one mark.
export function lateRuns(lateFrames: number[]): { first: number; count: number }[] {
  const runs: { first: number; count: number }[] = [];
  for (const n of lateFrames) {
    const last = runs[runs.length - 1];
    if (last && last.first + last.count === n) last.count += 1;
    else runs.push({ first: n, count: 1 });
  }
  return runs;
}

// "#rate=<policy>,<threshold ms>,<back-off %>,<lag ms>", any tail left out.
export function parseRateHash(hash: string): {
  policy?: string;
  thresholdUs?: number;
  backoffPct?: number;
  lagUs?: number;
} {
  for (const part of hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^rate=([a-z0-9.,-]+)$/i);
    if (!m) continue;
    const [policy, theta, pct, lag] = m[1].split(",");
    const num = (v: string | undefined) => (v !== undefined && /^\d+$/.test(v) ? Number(v) : undefined);
    const t = num(theta);
    const l = num(lag);
    return {
      policy: policy || undefined,
      thresholdUs: t === undefined ? undefined : t * 1000,
      backoffPct: num(pct),
      lagUs: l === undefined ? undefined : l * 1000,
    };
  }
  return {};
}
