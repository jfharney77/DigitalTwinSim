// DCI-371: where each seam is drawn on the platform map. Pure geometry, no
// React: PlatformView draws what this returns, and test/seamStitches.test.ts
// checks it against the engine's own trace and map.
//
// A seam joins two regions. Its line runs between their nearest edge
// midpoints and is drawn under the regions, so it shows only in the gaps
// between them. Its knot or hand-off mark sits in the middle of the longest
// stretch of that line no region covers, so a mark is never drawn over a
// label. Four of the six land in the gap between the orchestration column and
// the storage column, which is where the two products meet.

export interface Box {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface SeamLike {
  id: string;
  phase: string;
  title: string;
  separately: string;
  here: string;
  regions: [string, string] | string[];
}

export interface Point {
  x: number;
  y: number;
}

export type StitchMode = "platform" | "separate";

export interface Stitch {
  id: string;
  title: string;
  // What the reader is told: the platform's sentence when closed, the
  // two-product sentence when open.
  text: string;
  closed: boolean;
  a: Point;
  b: Point;
  // Where the knot (closed) or the hand-off mark (open) goes.
  mid: Point;
  // The two half-lines of an open stitch stop this far short of ``mid``.
  halves: [[Point, Point], [Point, Point]];
}

// A region counts as covering the line this far outside its own edge.
export const PAD = 0.3;
// An open stitch leaves this much on either side of its hand-off mark.
export const GAP = 1.2;

export const READING = "this twin's reading, not Dell's count";

function edgeMidpoints(b: Box): Point[] {
  return [
    { x: b.x + b.w / 2, y: b.y },
    { x: b.x + b.w, y: b.y + b.h / 2 },
    { x: b.x + b.w / 2, y: b.y + b.h },
    { x: b.x, y: b.y + b.h / 2 },
  ];
}

const dist = (p: Point, q: Point) => Math.hypot(q.x - p.x, q.y - p.y);
const at = (p: Point, q: Point, t: number): Point => ({
  x: p.x + (q.x - p.x) * t,
  y: p.y + (q.y - p.y) * t,
});

/** The part of segment p→q inside a box grown by PAD, as [t0, t1], or null. */
export function clip(p: Point, q: Point, b: Box): [number, number] | null {
  let t0 = 0;
  let t1 = 1;
  const dx = q.x - p.x;
  const dy = q.y - p.y;
  const edges: [number, number][] = [
    [-dx, p.x - (b.x - PAD)],
    [dx, b.x + b.w + PAD - p.x],
    [-dy, p.y - (b.y - PAD)],
    [dy, b.y + b.h + PAD - p.y],
  ];
  for (const [den, num] of edges) {
    if (den === 0) {
      if (num < 0) return null;
      continue;
    }
    const t = num / den;
    if (den < 0) t0 = Math.max(t0, t);
    else t1 = Math.min(t1, t);
    if (t0 >= t1) return null;
  }
  return [t0, t1];
}

/** The stretches of p→q that no box covers, as [t0, t1] in order. */
export function freeStretches(p: Point, q: Point, boxes: Box[]): [number, number][] {
  const covered = boxes
    .map((b) => clip(p, q, b))
    .filter((c): c is [number, number] => c !== null)
    .sort((m, n) => m[0] - n[0]);
  const free: [number, number][] = [];
  let from = 0;
  for (const [c0, c1] of covered) {
    if (c0 > from) free.push([from, c0]);
    from = Math.max(from, c1);
  }
  if (from < 1) free.push([from, 1]);
  return free;
}

/** The nearest pair of edge midpoints (of equals, the first found). */
export function anchors(a: Box, b: Box): [Point, Point] {
  let best: [Point, Point] | null = null;
  let shortest = Infinity;
  for (const p of edgeMidpoints(a)) {
    for (const q of edgeMidpoints(b)) {
      const length = dist(p, q);
      if (length < shortest - 1e-9) {
        shortest = length;
        best = [p, q];
      }
    }
  }
  return best!;
}

/** Seams a separately deployed pair has crossed by this step, in order. */
export function crossedSeams<S extends SeamLike>(seams: S[], phases: string[], phaseIndex: number): S[] {
  return seams.filter((s) => {
    const i = phases.indexOf(s.phase);
    return i >= 0 && i <= phaseIndex;
  });
}

/**
 * One stitch per seam crossed by the step at ``phaseIndex``: closed on the
 * platform's own map, open on the two-product map. Throws if that is not the
 * step's own ``cfHandoffs``, so the map and the counters cannot disagree.
 */
export function stitches(
  regions: Box[],
  seams: SeamLike[],
  phases: string[],
  phaseIndex: number,
  cfHandoffs: number,
  mode: StitchMode,
): Stitch[] {
  const crossed = crossedSeams(seams, phases, phaseIndex);
  if (crossed.length !== cfHandoffs) {
    throw new Error(
      `seams crossed by step ${phaseIndex} (${crossed.length}) and cfHandoffs (${cfHandoffs}) disagree`,
    );
  }
  const closed = mode === "platform";
  return crossed.map((seam) => {
    const [idA, idB] = seam.regions;
    const boxA = regions.find((r) => r.id === idA);
    const boxB = regions.find((r) => r.id === idB);
    if (!boxA || !boxB) throw new Error(`seam ${seam.id} names a region the map does not have`);
    const [a, b] = anchors(boxA, boxB);
    // The longest free stretch; of equals, the one nearer the second region.
    let pick: [number, number] = [0, 1];
    let longest = -1;
    for (const [f0, f1] of freeStretches(a, b, regions)) {
      if (f1 - f0 >= longest - 1e-9) {
        longest = f1 - f0;
        pick = [f0, f1];
      }
    }
    const tMid = (pick[0] + pick[1]) / 2;
    const mid = at(a, b, tMid);
    const length = dist(a, b) || 1;
    const gap = GAP / length;
    return {
      id: seam.id,
      title: seam.title,
      text: closed ? seam.here : seam.separately,
      closed,
      a,
      b,
      mid,
      halves: [
        [a, at(a, b, Math.max(0, tMid - gap))],
        [at(a, b, Math.min(1, tMid + gap)), b],
      ],
    };
  });
}

/** What a stitch says on hover and to a screen reader. */
export function stitchLabel(s: Stitch): string {
  const lead = s.closed ? "Seam closed here" : "Seam crossed by hand";
  return `${lead}: ${s.title}. ${s.text} (The seam list is ${READING}.)`;
}

/** The sentence added to the map's own accessible name. */
export function stitchSummary(list: Stitch[]): string {
  if (list.length === 0) return "";
  const what = list[0].closed
    ? "closed by the one control plane"
    : "each a hand-off between two consoles";
  return ` ${list.length} of 6 seams drawn, ${what}: ${list.map((s) => s.title).join("; ")}.`;
}
