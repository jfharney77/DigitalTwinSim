// The copy shelves and the gap gate, as pure functions of the trace
// (DCI-056). No React and no imports that run: `npm test` runs this file
// under node, which strips the types.
import type { CopyMark } from "./types";

export type SlotState = "intact" | "corrupt" | "empty";

export interface Slot {
  x: number;
  w: number;
  state: SlotState;
  /** "31 h old" for a copy, "" for an empty slot. */
  ageLabel: string;
  /** Copies (or empty slots) this tile stands for: 1 unless the shelf is collapsed. */
  count: number;
  /** True when this tile is one of a collapsed shelf's representatives. */
  collapsed: boolean;
}

export interface ShelfBox {
  x: number;
  w: number;
}

/** Below this pitch (map units per slot) a tile cannot show its hatch and
 *  cross, so the shelf collapses to one tile per state with a count. */
export const MIN_SLOT_PITCH = 0.8;
/** A collapsed shelf's tile width and the room each tile's count takes. */
export const COLLAPSED_TILE_W = 2.4;
export const COLLAPSED_PITCH = 8.5;
const TILE_SHARE = 0.82;

export function ageLabel(ageH: number): string {
  return `${ageH} h old`;
}

/**
 * One slot per retention position, left to right, the newest copy in the
 * rightmost slot and the empty slots at the left. `shelf` is oldest first,
 * as the engine emits it.
 *
 * When the box is too narrow for `retention` slots the result is collapsed:
 * at most three tiles (intact, corrupt, empty), each with the `count` it
 * stands for and, for copies, the age of the newest one it stands for.
 */
export function shelfSlots(shelf: readonly CopyMark[], retention: number, box: ShelfBox): Slot[] {
  const n = Math.max(retention, shelf.length, 0);
  if (n === 0) return [];
  const pitch = box.w / n;
  if (pitch >= MIN_SLOT_PITCH) {
    const empty = n - shelf.length;
    const w = pitch * TILE_SHARE;
    const inset = (pitch - w) / 2;
    return Array.from({ length: n }, (_, i): Slot => {
      const c = i >= empty ? shelf[i - empty] : null;
      return {
        x: box.x + i * pitch + inset,
        w,
        state: c ? (c.intact ? "intact" : "corrupt") : "empty",
        ageLabel: c ? ageLabel(c.ageH) : "",
        count: 1,
        collapsed: false,
      };
    });
  }
  const groups: { state: SlotState; count: number; newest: number | null }[] = [
    { state: "intact", count: 0, newest: null },
    { state: "corrupt", count: 0, newest: null },
    { state: "empty", count: n - shelf.length, newest: null },
  ];
  for (const c of shelf) {
    const g = groups[c.intact ? 0 : 1];
    g.count += 1;
    g.newest = g.newest === null ? c.ageH : Math.min(g.newest, c.ageH);
  }
  return groups
    .filter((g) => g.count > 0)
    .map((g, i): Slot => ({
      x: box.x + i * COLLAPSED_PITCH,
      w: COLLAPSED_TILE_W,
      state: g.state,
      ageLabel: g.newest === null ? "" : `newest ${ageLabel(g.newest)}`,
      count: g.count,
      collapsed: true,
    }));
}

export function isCollapsed(slots: readonly Slot[]): boolean {
  return slots.some((s) => s.collapsed);
}

export interface ShelfSummary {
  total: number;
  intact: number;
  corrupt: number;
  /** Age of the newest clean copy, or null when none is clean. */
  newestCleanAgeH: number | null;
  /** Index in the shelf of the newest clean copy, or -1. */
  newestCleanIndex: number;
}

export function shelfSummary(shelf: readonly CopyMark[]): ShelfSummary {
  let intact = 0;
  let newestCleanIndex = -1;
  shelf.forEach((c, i) => {
    if (c.intact) {
      intact += 1;
      if (newestCleanIndex < 0 || c.ageH <= shelf[newestCleanIndex].ageH) newestCleanIndex = i;
    }
  });
  return {
    total: shelf.length,
    intact,
    corrupt: shelf.length - intact,
    newestCleanAgeH: newestCleanIndex < 0 ? null : shelf[newestCleanIndex].ageH,
    newestCleanIndex,
  };
}

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

/** The line printed under a shelf. */
export function shelfCaption(shelf: readonly CopyMark[], whenEmpty: string): string {
  const s = shelfSummary(shelf);
  if (s.total === 0) return whenEmpty;
  return s.newestCleanAgeH === null
    ? "no clean copy left"
    : `newest clean copy: ${ageLabel(s.newestCleanAgeH)}`;
}

/** "4 intact, 2 corrupt" — the count line beside a shelf. */
export function shelfCounts(shelf: readonly CopyMark[]): string {
  const s = shelfSummary(shelf);
  return `${s.intact} intact, ${s.corrupt} corrupt`;
}

/** What a screen reader hears for a shelf:
 *  "6 copies: 4 intact, 2 corrupt; newest clean copy 31 hours old". */
export function describeShelf(shelf: readonly CopyMark[], retention: number): string {
  const s = shelfSummary(shelf);
  if (s.total === 0) return `no copies held, ${plural(retention, "slot", "slots")} empty`;
  const newest =
    s.newestCleanAgeH === null
      ? "no clean copy left"
      : `newest clean copy ${plural(s.newestCleanAgeH, "hour", "hours")} old`;
  return `${plural(s.total, "copy", "copies")}: ${s.intact} intact, ${s.corrupt} corrupt; ${newest}`;
}

/** The gate is drawn only when the configuration has a vault. */
export function gateDrawn(nextSyncInH: number): boolean {
  return nextSyncInH >= 0;
}

/** Open in the sync hour, and only then, unless a detector has suspended
 *  the sync. */
export function gateOpen(nextSyncInH: number, suspended = false): boolean {
  return nextSyncInH === 0 && !suspended;
}

/** What a screen reader hears for the gap: "closed, opens in 5 hours". */
export function describeGate(nextSyncInH: number, suspended = false): string {
  if (!gateDrawn(nextSyncInH)) return "no vault behind it, so it never opens";
  if (suspended) return "closed, sync suspended after detection";
  if (gateOpen(nextSyncInH)) return "open for this hour's vault sync";
  return `closed, opens in ${plural(nextSyncInH, "hour", "hours")}`;
}

/** How much of the countdown ring is still filled: 1 just after a sync,
 *  falling to 0 as the next one arrives. */
export function ringFraction(nextSyncInH: number, syncEveryH: number): number {
  if (!gateDrawn(nextSyncInH) || syncEveryH <= 0) return 0;
  return Math.max(0, Math.min(1, nextSyncInH / syncEveryH));
}

/**
 * True when stepping from `prev` to `cur` is the moment the repository's
 * copies are marked bad: some were clean, now none is.
 */
export function isSweep(
  prev: readonly CopyMark[] | null | undefined,
  prevT: number,
  cur: readonly CopyMark[],
  curT: number,
): boolean {
  if (!prev || curT <= prevT || cur.length === 0) return false;
  return prev.some((c) => c.intact) && !cur.some((c) => c.intact);
}

/**
 * The shelf to draw on frame `step` of `steps` of the sweep: the newest
 * `ceil(n * step / steps)` copies already show their new state, the older
 * ones still show what they were on the previous tick. A copy that did not
 * exist on the previous tick shows its new state at once. Frame `steps` is
 * `cur` itself.
 */
export function sweepShelf(
  prev: readonly CopyMark[],
  prevT: number,
  cur: readonly CopyMark[],
  curT: number,
  step: number,
  steps = 3,
): CopyMark[] {
  const n = cur.length;
  const turned = Math.min(n, Math.ceil((n * Math.max(0, step)) / steps));
  const before = new Map(prev.map((c) => [prevT - c.ageH, c.intact]));
  return cur.map((c, i) => {
    if (i >= n - turned) return { ...c };
    const was = before.get(curT - c.ageH);
    return { ageH: c.ageH, intact: was === undefined ? c.intact : was };
  });
}
