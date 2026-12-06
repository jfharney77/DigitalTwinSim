// DCI-003: lane afterglow. A lane keeps a fading glow after it finishes work,
// so the die shows where work has just been as well as where it is now.
//
// The heat is a pure function of (trace, cursor), never of a timer:
//
//   heat[i] = max over the last W states s <= c, where lane i was active in
//             state s, of decay^(c - s)
//
// Because decay < 1 the maximum is always the most recent active state, so
// the whole thing reduces to "the index of the last state in which lane i was
// active". That index is what is stored, and it is what makes the incremental
// update exact: advancing the cursor by one only overwrites the lanes active
// in the new state. Scrubbing back recomputes from scratch and lands on the
// same numbers (frontend/tests/laneHeat.test.mjs holds both paths equal).
//
// W and decay are drawing constants, like a stroke width. They are not model
// outputs and nothing on the page quotes them as a number.
import { useMemo, useRef } from "react";
import type { CoreState, SimState } from "./types";

export const TRAIL_WINDOW = 8; // states, counting the current one
export const TRAIL_DECAY = 0.6; // per state of age

/** Minimal state shape the heat needs (keeps the pure core easy to test). */
export type HeatState = Pick<SimState, "coreState" | "gpu">;

export interface LaneHeat {
  /** 0..1 per lane. 1 means active in the current state. */
  heat: number[];
  /** What the lane was doing when it was last active; null when heat is 0. */
  lastState: (CoreState | null)[];
  /** Per SM: the most lanes active at once in any state of the window. */
  smPeak: number[];
  /** Per SM: the hottest lane's heat (how recently the SM did anything). */
  smHeat: number[];
  /** Per SM: the state of that hottest lane; null when smHeat is 0. */
  smLastState: (CoreState | null)[];
}

/**
 * Does state s paint this die? Single-die traces carry gpu = null on every
 * state. In two-die traces (spec_27) a state belongs to one die, and the
 * shared idle/exchange/done states (gpu = null) have no busy lanes.
 */
function counts(s: HeatState, gpu: number | null): boolean {
  return gpu == null || s.gpu == null || s.gpu === gpu;
}

/**
 * From scratch: for each lane, the index of the most recent state in
 * (cursor - window, cursor] where it was active, or -1.
 */
export function lastActiveFromScratch(
  trace: readonly HeatState[],
  cursor: number,
  lanes: number,
  window: number = TRAIL_WINDOW,
  gpu: number | null = null,
): Int32Array {
  const last = new Int32Array(lanes).fill(-1);
  const c = Math.min(cursor, trace.length - 1);
  const from = Math.max(0, c - window + 1);
  // Oldest first, so a newer active state overwrites an older one.
  for (let s = from; s <= c; s++) {
    const st = trace[s];
    if (!counts(st, gpu)) continue;
    const cs = st.coreState;
    const n = Math.min(lanes, cs.length);
    for (let i = 0; i < n; i++) if (cs[i] !== "idle") last[i] = s;
  }
  return last;
}

/**
 * Incremental: given the answer for cursor - 1, the answer for cursor.
 * Entries older than the window stay in the array and are ignored when the
 * heat is read, which is why this equals the from-scratch result.
 */
export function advanceLastActive(
  prev: Int32Array,
  trace: readonly HeatState[],
  cursor: number,
  gpu: number | null = null,
): Int32Array {
  const st = trace[cursor];
  if (!st || !counts(st, gpu)) return prev;
  const cs = st.coreState;
  const n = Math.min(prev.length, cs.length);
  let next = prev;
  for (let i = 0; i < n; i++) {
    if (cs[i] !== "idle") {
      if (next === prev) next = prev.slice();
      next[i] = cursor;
    }
  }
  return next;
}

/** Lanes of one SM active in one state (memoised per state by the hook). */
function smCountsOf(s: HeatState, lanesPerSM: number, smCount: number): Uint16Array {
  const out = new Uint16Array(smCount);
  const cs = s.coreState;
  const n = Math.min(cs.length, smCount * lanesPerSM);
  for (let i = 0; i < n; i++) if (cs[i] !== "idle") out[(i / lanesPerSM) | 0]++;
  return out;
}

/** Turn "last active at" into what the renderer paints. */
export function heatFromLastActive(
  last: Int32Array,
  trace: readonly HeatState[],
  cursor: number,
  lanesPerSM: number,
  window: number = TRAIL_WINDOW,
  decay: number = TRAIL_DECAY,
  gpu: number | null = null,
  smCountCache?: Map<number, Uint16Array>,
): LaneHeat {
  const lanes = last.length;
  const smCount = Math.ceil(lanes / lanesPerSM);
  const c = Math.min(cursor, trace.length - 1);
  const heat = new Array<number>(lanes).fill(0);
  const lastState = new Array<CoreState | null>(lanes).fill(null);
  const smHeat = new Array<number>(smCount).fill(0);
  const smLastState = new Array<CoreState | null>(smCount).fill(null);
  // decay^age for every age inside the window, computed once.
  const pow = new Array<number>(window);
  for (let a = 0; a < window; a++) pow[a] = Math.pow(decay, a);
  for (let i = 0; i < lanes; i++) {
    const s = last[i];
    if (s < 0) continue;
    const age = c - s;
    if (age < 0 || age >= window) continue;
    const h = pow[age];
    heat[i] = h;
    lastState[i] = trace[s].coreState[i];
    const m = (i / lanesPerSM) | 0;
    if (h > smHeat[m]) {
      smHeat[m] = h;
      smLastState[m] = lastState[i];
    }
  }
  const smPeak = new Array<number>(smCount).fill(0);
  const from = Math.max(0, c - window + 1);
  for (let s = from; s <= c; s++) {
    const st = trace[s];
    if (!st || !counts(st, gpu)) continue;
    let row = smCountCache?.get(s);
    if (!row) {
      row = smCountsOf(st, lanesPerSM, smCount);
      smCountCache?.set(s, row);
    }
    for (let m = 0; m < smCount; m++) if (row[m] > smPeak[m]) smPeak[m] = row[m];
  }
  return { heat, lastState, smPeak, smHeat, smLastState };
}

/** The whole thing in one call, from scratch. The reference the hook must equal. */
export function laneHeat(
  trace: readonly HeatState[],
  cursor: number,
  lanes: number,
  lanesPerSM: number,
  window: number = TRAIL_WINDOW,
  decay: number = TRAIL_DECAY,
  gpu: number | null = null,
): LaneHeat {
  const last = lastActiveFromScratch(trace, cursor, lanes, window, gpu);
  return heatFromLastActive(last, trace, cursor, lanesPerSM, window, decay, gpu);
}

interface HeatMemo {
  trace: readonly HeatState[];
  lanes: number;
  window: number;
  gpu: number | null;
  cursor: number;
  last: Int32Array;
  smCounts: Map<number, Uint16Array>;
  lanesPerSM: number;
}

/**
 * Heat for the die at the playback cursor, or null when the trail is off
 * (the renderer then draws exactly what it drew before this existed).
 *
 * A one-state advance updates the previous answer; any other move (scrub,
 * Reset, a new trace, a different die) recomputes from scratch.
 */
export function useLaneHeat(
  trace: readonly SimState[],
  cursor: number,
  opts: {
    enabled: boolean;
    lanes: number;
    lanesPerSM: number;
    gpu?: number | null;
    window?: number;
    decay?: number;
  },
): LaneHeat | null {
  const { enabled, lanes, lanesPerSM } = opts;
  const gpu = opts.gpu ?? null;
  const window = opts.window ?? TRAIL_WINDOW;
  const decay = opts.decay ?? TRAIL_DECAY;
  const memo = useRef<HeatMemo | null>(null);
  return useMemo(() => {
    if (!enabled || trace.length === 0 || lanes <= 0 || lanesPerSM <= 0) {
      memo.current = null;
      return null;
    }
    const c = Math.max(0, Math.min(cursor, trace.length - 1));
    const m = memo.current;
    const same =
      m != null &&
      m.trace === trace &&
      m.lanes === lanes &&
      m.lanesPerSM === lanesPerSM &&
      m.window === window &&
      m.gpu === gpu;
    let last: Int32Array;
    if (same && m.cursor === c) last = m.last;
    else if (same && m.cursor + 1 === c) last = advanceLastActive(m.last, trace, c, gpu);
    else last = lastActiveFromScratch(trace, c, lanes, window, gpu);
    const smCounts = same ? m.smCounts : new Map<number, Uint16Array>();
    memo.current = { trace, lanes, lanesPerSM, window, gpu, cursor: c, last, smCounts };
    return heatFromLastActive(last, trace, c, lanesPerSM, window, decay, gpu, smCounts);
  }, [enabled, trace, cursor, lanes, lanesPerSM, gpu, window, decay]);
}
