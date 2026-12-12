// DCI-076: the arithmetic behind ChassisView's fan-bill ribbons and the PSU
// efficiency sparkline. Pure: no React, no DOM, no imports, so Node's own
// test runner reads it directly (test/ribbons.test.ts, `npm test`).
//
// A ribbon is one powered sled's share of the tick's fan watts, drawn as a
// band from the bottom of its bay to the top of the fan wall. Along the wall
// the ribbons sit side by side in slot order and together cover the live
// fans exactly once. The bill itself is the simulator's own allocation
// (backend/app/fanbill.py). It is not a measurement and not a Dell billing
// method, and nothing here changes it.

/** A ribbon narrower than this at the wall is drawn as a hairline. viewBox units. */
export const HAIRLINE_BELOW = 0.3;
/** A ribbon at least this wide at the wall carries its watts. viewBox units. */
export const LABEL_AT_LEAST = 4;

/** The bottom edge of a powered bay; null for an empty bay. */
export interface BayEdge {
  x: number;
  w: number;
}

/** One fan of the wall, left to right. A dead fan takes no ribbon. */
export interface FanEdge {
  x: number;
  w: number;
  alive: boolean;
}

/** One trapezoid: [bx0, bx1] on the bay's bottom edge, [x0, x1] on the wall's top edge. */
export interface RibbonPiece {
  bx0: number;
  bx1: number;
  x0: number;
  x1: number;
}

export interface Ribbon {
  /** Slot index, 0 to 7. */
  slot: number;
  /** This sled's bill on this tick, W. */
  watts: number;
  /** watts / (the sum of the drawn bills), 0 to 1. */
  share: number;
  /** Total width along the wall, viewBox units: share x the live wall width. */
  width: number;
  /** One piece when the ribbon lands on one unbroken run of live fans; more when a dead fan splits it. */
  pieces: RibbonPiece[];
  /** One of the two largest payers, and paying more than the sleds left unmarked. */
  top: boolean;
  hairline: boolean;
  labelled: boolean;
}

/** Unbroken runs of live fans as [x0, x1] spans. The gap between two live neighbours belongs to the run. */
export function liveRuns(fans: readonly FanEdge[]): [number, number][] {
  const runs: [number, number][] = [];
  let open: [number, number] | null = null;
  for (const f of fans) {
    if (!f.alive) {
      open = null;
      continue;
    }
    if (open) open[1] = f.x + f.w;
    else {
      open = [f.x, f.x + f.w];
      runs.push(open);
    }
  }
  return runs;
}

/**
 * One ribbon per powered sled.
 *
 * `bill[i]` is sled i's share of the fan watts and `bays[i]` its bay's bottom
 * edge (null for an empty bay, which draws nothing). A ribbon's width at the
 * wall is its share of the bill times the live wall width. The share is taken
 * over the sum of the drawn bills, which the engine keeps equal to `fanWatts`
 * (the wire rounds each to a milliwatt), so the ribbons cover the live wall
 * exactly once with no sliver left over from rounding. No fan watts, no live
 * fan or no bill gives no ribbons.
 */
export function ribbonLayout(
  bill: readonly number[],
  fanWatts: number,
  bays: readonly (BayEdge | null)[],
  fans: readonly FanEdge[],
): Ribbon[] {
  if (!(fanWatts > 0)) return [];
  const runs = liveRuns(fans);
  const wallWidth = runs.reduce((a, [x0, x1]) => a + (x1 - x0), 0);
  if (!(wallWidth > 0)) return [];
  const drawn = bays
    .map((bay, slot) => ({ bay, slot, watts: Math.max(0, bill[slot] ?? 0) }))
    .filter((d): d is { bay: BayEdge; slot: number; watts: number } => d.bay !== null);
  const total = drawn.reduce((a, d) => a + d.watts, 0);
  if (!(total > 0)) return [];

  // The two largest payers, unless they pay the same as a sled left unmarked:
  // eight equal bills mark nobody, one loud sled among seven equals marks one.
  const ranked = [...drawn].sort((a, b) => b.watts - a.watts || a.slot - b.slot);
  const third = ranked.length > 2 ? ranked[2].watts : -1;
  const top = new Set(
    ranked.slice(0, 2).filter((d) => d.watts > third + 1e-9).map((d) => d.slot),
  );

  const out: Ribbon[] = [];
  let cursor = 0; // distance along the live wall, dead fans skipped
  for (const d of drawn) {
    const share = d.watts / total;
    const width = share * wallWidth;
    const from = cursor;
    const to = cursor + width;
    cursor = to;
    const pieces: RibbonPiece[] = [];
    let runStart = 0;
    for (const [x0, x1] of runs) {
      const runEnd = runStart + (x1 - x0);
      const a = Math.max(from, runStart);
      const b = Math.min(to, runEnd);
      if (b > a || (width === 0 && a === b && from >= runStart && from < runEnd)) {
        const f0 = width > 0 ? (a - from) / width : 0;
        const f1 = width > 0 ? (b - from) / width : 1;
        pieces.push({
          bx0: d.bay.x + d.bay.w * f0,
          bx1: d.bay.x + d.bay.w * f1,
          x0: x0 + (a - runStart),
          x1: x0 + (b - runStart),
        });
      }
      runStart = runEnd;
    }
    if (pieces.length === 0) continue; // a zero bill at the very end of the wall
    out.push({
      slot: d.slot,
      watts: d.watts,
      share,
      width,
      pieces,
      top: top.has(d.slot),
      hairline: width < HAIRLINE_BELOW,
      labelled: width >= LABEL_AT_LEAST,
    });
  }
  return out;
}

/** Efficiency at a load fraction (0 to 1) on a piecewise-linear curve of [load, efficiency] points. */
export function curveAt(curve: readonly (readonly [number, number])[], load: number): number {
  if (curve.length === 0) return 0;
  if (load <= curve[0][0]) return curve[0][1];
  for (let i = 1; i < curve.length; i++) {
    const [l1, e1] = curve[i];
    if (load <= l1) {
      const [l0, e0] = curve[i - 1];
      return l1 === l0 ? e1 : e0 + ((e1 - e0) * (load - l0)) / (l1 - l0);
    }
  }
  return curve[curve.length - 1][1];
}

export interface Sparkline {
  /** "x,y x,y ..." for a <polyline>. */
  points: string;
  /** Where the tick's load sits on the curve; null with no live pool. */
  dot: { x: number; y: number } | null;
}

/**
 * The PSU efficiency curve in a box, load 0 to 100 % left to right and
 * efficiency bottom to top between the curve's own lowest and highest points.
 * The dot's x is the tick's `psuLoadPct`; its y is the curve read at that load.
 */
export function sparkline(
  curve: readonly (readonly [number, number])[],
  loadPct: number | null,
  box: { x: number; y: number; w: number; h: number },
): Sparkline {
  if (curve.length < 2) return { points: "", dot: null };
  const effs = curve.map((p) => p[1]);
  const lo = Math.min(...effs);
  const hi = Math.max(...effs);
  const px = (load: number) => box.x + box.w * Math.max(0, Math.min(1, load));
  const py = (eff: number) => box.y + box.h * (1 - (hi > lo ? (eff - lo) / (hi - lo) : 0.5));
  const round = (v: number) => Math.round(v * 1000) / 1000;
  const points = curve.map(([l, e]) => `${round(px(l))},${round(py(e))}`).join(" ");
  if (loadPct === null) return { points, dot: null };
  const load = Math.max(0, Math.min(1, loadPct / 100));
  return { points, dot: { x: px(load), y: py(curveAt(curve, load)) } };
}
