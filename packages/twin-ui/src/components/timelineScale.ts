/**
 * The proportional timeline's arithmetic, with no React in it, so it runs
 * under `node --test` (packages/twin-ui/test/timeline.test.ts).
 */

export type TimelineScale = "sqrt" | "linear";

/** The narrowest a segment is drawn, as a share of the strip, whatever its cost. */
export const MIN_SEGMENT_PERCENT = 1.5;

/**
 * One width per step, in percent of the strip, summing to 100.
 *
 * `sqrt` keeps a 240-second step from reducing every other step to a
 * hairline: widths follow the square root of the cost. Whatever the scale, no
 * segment is drawn narrower than `minPercent`; the width that costs is taken
 * from the wider segments in proportion.
 */
export function segmentWidths(
  costs: readonly number[],
  scale: TimelineScale = "sqrt",
  minPercent: number = MIN_SEGMENT_PERCENT,
): number[] {
  const n = costs.length;
  if (n === 0) return [];
  const weights = costs.map((c) => {
    const v = Number.isFinite(c) && c > 0 ? c : 0;
    return scale === "sqrt" ? Math.sqrt(v) : v;
  });
  const floor = Math.min(minPercent, 100 / n);
  const total = weights.reduce((a, b) => a + b, 0);
  if (total === 0) return costs.map(() => 100 / n);

  // Pin the segments that fall under the floor, share what is left among the
  // rest by weight, and repeat until nothing new falls under.
  const pinned = new Array<boolean>(n).fill(false);
  for (;;) {
    const free = weights.reduce((a, w, i) => (pinned[i] ? a : a + w), 0);
    const room = 100 - floor * pinned.filter(Boolean).length;
    let changed = false;
    for (let i = 0; i < n; i++) {
      if (!pinned[i] && (free === 0 || (weights[i] / free) * room < floor)) {
        pinned[i] = true;
        changed = true;
      }
    }
    if (!changed) {
      return weights.map((w, i) => (pinned[i] ? floor : (w / free) * room));
    }
    if (pinned.every(Boolean)) return costs.map(() => 100 / n);
  }
}

/** The step that costs the most, or -1 when no single step does. */
export function longestIndex(costs: readonly number[]): number {
  if (costs.length === 0) return -1;
  const max = Math.max(...costs);
  const first = costs.indexOf(max);
  return costs.lastIndexOf(max) === first ? first : -1;
}

/** Which step a point `percent` of the way along the strip falls in. */
export function indexAtPercent(widths: readonly number[], percent: number): number {
  let edge = 0;
  for (let i = 0; i < widths.length; i++) {
    edge += widths[i];
    if (percent < edge) return i;
  }
  return Math.max(0, widths.length - 1);
}

/** Where a step's segment sits: its left edge and centre, in percent. */
export function segmentSpan(widths: readonly number[], index: number): { left: number; centre: number } {
  let left = 0;
  for (let i = 0; i < index && i < widths.length; i++) left += widths[i];
  return { left, centre: left + (widths[index] ?? 0) / 2 };
}

/**
 * The step a key press moves the cursor to, or null for a key the timeline
 * does not handle. Arrows move one step; Home and End jump to the ends.
 */
export function keyTarget(key: string, cursor: number, count: number): number | null {
  if (count === 0) return null;
  const clamp = (i: number) => Math.max(0, Math.min(count - 1, i));
  switch (key) {
    case "ArrowRight":
    case "ArrowUp":
      return clamp(cursor + 1);
    case "ArrowLeft":
    case "ArrowDown":
      return clamp(cursor - 1);
    case "Home":
      return 0;
    case "End":
      return count - 1;
    default:
      return null;
  }
}

/** Phases in order of first appearance; a step's colour slot is its phase's place here. */
export function phaseOrder(phases: readonly string[]): string[] {
  const seen: string[] = [];
  for (const p of phases) if (!seen.includes(p)) seen.push(p);
  return seen;
}

export function scaleSentence(scale: TimelineScale, minPercent: number = MIN_SEGMENT_PERCENT): string {
  const rule =
    scale === "sqrt"
      ? "Width follows the square root of each step's cost, not the cost itself"
      : "Width is proportional to each step's cost";
  return `${rule}; no step is drawn narrower than ${minPercent}% of the strip. Hover a segment for its true value.`;
}
