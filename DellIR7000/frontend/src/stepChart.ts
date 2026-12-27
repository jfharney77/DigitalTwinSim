// Geometry and wording for the load-step charts (DCI-248). Pure, so it is
// tested without a browser: test/stepChart.test.ts.

export interface ChartSample {
  t: number;
  flowLpm: number;
  riseK: number;
}

export interface Frame {
  x: number;
  y: number;
  w: number;
  h: number;
  tMin: number;
  tMax: number;
  vMin: number;
  vMax: number;
}

export const xAt = (f: Frame, t: number) =>
  f.x + ((t - f.tMin) / (f.tMax - f.tMin)) * f.w;

// Values outside the frame land on its edge, so nothing is drawn through the
// title. linePath lifts the pen there.
export const yAt = (f: Frame, v: number) => {
  const c = Math.max(f.vMin, Math.min(f.vMax, v));
  return f.y + f.h - ((c - f.vMin) / (f.vMax - f.vMin)) * f.h;
};

export function linePath(
  f: Frame,
  samples: ChartSample[],
  pick: (s: ChartSample) => number,
): string {
  const parts: string[] = [];
  let off = false; // the last point drawn was past the top of the frame
  for (const s of samples) {
    if (s.t < f.tMin || s.t > f.tMax) continue;
    // A curve above the chart stops at its edge: a line run along the edge
    // would read as a level the coolant settles at.
    const over = pick(s) > f.vMax;
    if (over && off) continue;
    off = over;
    parts.push(
      `${parts.length ? "L" : "M"}${xAt(f, s.t).toFixed(1)} ${yAt(f, pick(s)).toFixed(1)}`,
    );
  }
  return parts.join(" ");
}

// Round tick values: about `count` of them, on 1, 2 or 5 times a power of ten.
export function ticks(min: number, max: number, count = 5): number[] {
  const raw = (max - min) / count;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * pow).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step)
    out.push(Math.round(v * 1e6) / 1e6);
  return out;
}

// The window each case is drawn in. The big step is over in two minutes; the
// small one is drawn whole, because its point is that one run never settles.
// The big step's rise axis stops at 22 K: the held flow leaves it, and the
// page says so, so the other four are not squeezed flat.
export function windowFor(caseId: string): { tMax: number; rise: [number, number] } {
  return caseId === "light"
    ? { tMax: 300, rise: [0, 14] }
    : { tMax: 120, rise: [0, 22] };
}

// The flow axis reaches the highest flow any run shows in the window, rounded
// up to the next 50 L/min, so no curve is drawn clipped.
export function flowTop(runs: { samples: ChartSample[] }[], tMax: number): number {
  let top = 50;
  for (const r of runs)
    for (const s of r.samples) if (s.t <= tMax && s.flowLpm > top) top = s.flowLpm;
  return Math.ceil(top / 50) * 50;
}

export function leavesChart(samples: ChartSample[], tMax: number, vMax: number) {
  return samples.some((s) => s.t <= tMax && s.riseK > vMax);
}

export const settleText = (seconds: number | null) =>
  seconds === null
    ? "not settled"
    : seconds === 0
      ? "never left"
      : `${seconds.toFixed(1)} s`;

export const aboveText = (seconds: number) =>
  seconds === 0 ? "never" : `${seconds.toFixed(1)} s`;

// "1/84.5" for a load-following flow; "1" for full flow.
export const pumpText = (oneIn: number) =>
  oneIn <= 1 ? "all of it" : `1/${oneIn.toFixed(1)}`;

export const kw = (watts: number) => `${Math.round(watts / 1000)} kW`;

// #loadstep, #loadstep/<strategy>, with optional &case= and &delay=.
export function parseHash(
  hash: string,
  strategies: readonly string[],
  delays: readonly number[],
): { strategy: string | null; caseId: string | null; delay: number | null } {
  const [head, ...rest] = hash.replace(/^#/, "").split("&");
  const m = head.match(/^loadstep\/([a-z-]+)$/);
  const strategy = m && strategies.includes(m[1]) ? m[1] : null;
  let caseId: string | null = null;
  let delay: number | null = null;
  for (const part of rest) {
    const [k, v] = part.split("=");
    if (k === "case" && (v === "full" || v === "light")) caseId = v;
    if (k === "delay" && delays.includes(Number(v))) delay = Number(v);
  }
  return { strategy, caseId, delay };
}

export function buildHash(strategy: string, caseId: string, delay: number, defaultDelay: number) {
  let h = `loadstep/${strategy}`;
  if (caseId !== "full") h += `&case=${caseId}`;
  if (delay !== defaultDelay) h += `&delay=${delay}`;
  return h;
}
