// The boot ribbon's arithmetic, kept apart from the drawing so it can be
// tested without a browser (DCI-361). Everything is read from the trace the
// backend serves: a step is stamped at its END, so its length is its stamp
// minus the stamp before it (the engine's own convention), and its energy is
// that length times the step's watts. Nothing here is measured on a server;
// the trace's seconds and watts are the twin's illustrative values.

export interface RibbonStep {
  step: number;
  phase: string;
  label: string;
  activeRegions: string[];
  powerWatts: number;
  elapsedSeconds: number;
  managementReachable?: boolean;
  day?: number;
  week?: number;
}

export interface Segment {
  step: number; // index into the trace
  label: string;
  x0: number; // seconds at which the step starts
  width: number; // seconds
  height: number; // watts
  joules: number;
  joulesSoFar: number; // energy from t=0 to the end of this step
  kind: string | null;
}

export interface Mark {
  id: "reachable" | "console" | "dark" | "back";
  step: number;
  seconds: number;
  label: string;
}

/** The ribbon is drawn for traces told in seconds of one boot or one update:
 * not the sixty-day and thirteen-week scenarios, whose steps are days. */
export function hasRibbon(trace: RibbonStep[]): boolean {
  if (trace.length < 2) return false;
  if (trace.some((s) => s.day !== undefined || s.week !== undefined)) return false;
  for (let i = 1; i < trace.length; i++) {
    if (trace[i].elapsedSeconds < trace[i - 1].elapsedSeconds) return false;
  }
  return trace[trace.length - 1].elapsedSeconds > 0;
}

/** The kind most of a step's active blocks have; a tie goes to the kind that
 * comes first in `order` (the map's own KINDS list). */
export function dominantKind(
  regions: string[],
  kindOf: Record<string, string>,
  order: readonly string[],
): string | null {
  const counts = new Map<string, number>();
  for (const id of regions) {
    const k = kindOf[id];
    if (k) counts.set(k, (counts.get(k) ?? 0) + 1);
  }
  let best: string | null = null;
  let bestCount = 0;
  for (const k of order) {
    const n = counts.get(k) ?? 0;
    if (n > bestCount) {
      best = k;
      bestCount = n;
    }
  }
  return best;
}

/** One segment for every step that takes time (the opening state takes none). */
export function segments(
  trace: RibbonStep[],
  kindOf: Record<string, string> = {},
  order: readonly string[] = [],
): Segment[] {
  const out: Segment[] = [];
  let joulesSoFar = 0;
  for (let i = 1; i < trace.length; i++) {
    const x0 = trace[i - 1].elapsedSeconds;
    const width = trace[i].elapsedSeconds - x0;
    if (width <= 0) continue;
    const joules = width * trace[i].powerWatts;
    joulesSoFar += joules;
    out.push({
      step: i,
      label: trace[i].label,
      x0,
      width,
      height: trace[i].powerWatts,
      joules,
      joulesSoFar,
      kind: dominantKind(trace[i].activeRegions, kindOf, order),
    });
  }
  return out;
}

/** Energy from t=0 to the end of step `cursor`. */
export function joulesAt(trace: RibbonStep[], cursor: number): number {
  let j = 0;
  for (let i = 1; i <= cursor && i < trace.length; i++) {
    j += (trace[i].elapsedSeconds - trace[i - 1].elapsedSeconds) * trace[i].powerWatts;
  }
  return j;
}

/** The moments worth a line on the ribbon. A trace that reports
 * `managementReachable` (the firmware update) gets the outage: where
 * management goes dark and where it answers again. Any other trace gets the
 * bring-up's two: the first step that lights the management NIC, and the
 * first step in the `ready` phase. */
export function marks(trace: RibbonStep[]): Mark[] {
  const out: Mark[] = [];
  if (trace.some((s) => s.managementReachable !== undefined)) {
    const dark = trace.findIndex((s) => s.managementReachable === false);
    if (dark < 0) return out;
    out.push({ id: "dark", step: dark, seconds: trace[dark].elapsedSeconds, label: "management dark" });
    const back = trace.findIndex((s, i) => i > dark && s.managementReachable === true);
    if (back >= 0) {
      out.push({ id: "back", step: back, seconds: trace[back].elapsedSeconds, label: "reachable again" });
    }
    return out;
  }
  const nic = trace.findIndex((s) => s.activeRegions.includes("nic"));
  if (nic >= 0) {
    out.push({ id: "reachable", step: nic, seconds: trace[nic].elapsedSeconds, label: "reachable" });
  }
  const ready = trace.findIndex((s) => s.phase === "ready");
  if (ready >= 0) {
    out.push({ id: "console", step: ready, seconds: trace[ready].elapsedSeconds, label: "console live" });
  }
  return out;
}

export interface Summary {
  totalSeconds: number;
  totalJoules: number;
  // Bring-up only: the figures up to the first `ready` step.
  readySeconds: number | null;
  readyJoules: number | null;
  readyMeanWatts: number | null;
  longest: Segment | null;
  longestShareOfReady: number | null; // percent of the seconds to ready
  reachableSeconds: number | null;
  reachableShareOfReady: number | null; // percent
  // Firmware update only.
  outageSeconds: number | null;
}

const pct = (a: number, b: number) => Math.round((1000 * a) / b) / 10;

export function summary(trace: RibbonStep[]): Summary {
  const segs = segments(trace);
  const ms = marks(trace);
  const last = segs[segs.length - 1];
  const ready = ms.find((m) => m.id === "console") ?? null;
  const reachable = ms.find((m) => m.id === "reachable") ?? null;
  const dark = ms.find((m) => m.id === "dark");
  const back = ms.find((m) => m.id === "back");
  const readyJoules = ready ? joulesAt(trace, ready.step) : null;
  const longest = segs.reduce<Segment | null>(
    (a, s) => (a === null || s.width > a.width ? s : a),
    null,
  );
  const usable = ready !== null && ready.seconds > 0;
  return {
    totalSeconds: last ? last.x0 + last.width : 0,
    totalJoules: last ? last.joulesSoFar : 0,
    readySeconds: ready ? ready.seconds : null,
    readyJoules,
    readyMeanWatts:
      usable && readyJoules !== null
        ? Math.round((10 * readyJoules) / ready.seconds) / 10
        : null,
    longest,
    longestShareOfReady: usable && longest ? pct(longest.width, ready.seconds) : null,
    reachableSeconds: reachable ? reachable.seconds : null,
    reachableShareOfReady: usable && reachable ? pct(reachable.seconds, ready.seconds) : null,
    outageSeconds: dark && back ? back.seconds - dark.seconds : null,
  };
}

/** Where each segment is drawn on a strip `width` units wide. A segment is
 * never drawn narrower than `minWidth`, so a 1 s step beside a 25 s one stays
 * visible; the others give up the difference in proportion. The true seconds
 * stay in the segment (and in its accessible name). */
export function layout(
  segs: Segment[],
  width: number,
  minWidth = 0,
): { x: number; w: number }[] {
  const total = segs.reduce((a, s) => a + s.width, 0);
  if (total <= 0) return segs.map(() => ({ x: 0, w: 0 }));
  const floor = Math.min(minWidth, width / segs.length);
  const pinned = new Set<number>();
  let scale = width / total;
  for (;;) {
    const free = segs.reduce((a, s, i) => (pinned.has(i) ? a : a + s.width), 0);
    scale = free > 0 ? (width - pinned.size * floor) / free : 0;
    const before = pinned.size;
    segs.forEach((s, i) => {
      if (!pinned.has(i) && s.width * scale < floor) pinned.add(i);
    });
    if (pinned.size === before) break;
  }
  let x = 0;
  return segs.map((s, i) => {
    const w = pinned.has(i) ? floor : s.width * scale;
    const at = { x, w };
    x += w;
    return at;
  });
}

/** The drawn x of a time, through the same layout (linear inside a segment). */
export function xAt(
  seconds: number,
  segs: Segment[],
  boxes: { x: number; w: number }[],
): number {
  if (segs.length === 0) return 0;
  if (seconds <= segs[0].x0) return boxes[0].x;
  for (let i = 0; i < segs.length; i++) {
    const s = segs[i];
    if (seconds <= s.x0 + s.width) {
      return boxes[i].x + ((seconds - s.x0) / s.width) * boxes[i].w;
    }
  }
  const lastBox = boxes[boxes.length - 1];
  return lastBox.x + lastBox.w;
}
