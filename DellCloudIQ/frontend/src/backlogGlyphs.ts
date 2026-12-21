// DCI-350: the arithmetic and layout behind PlatformView's waiting pile, data
// age tags and backfill crossing. Pure: every quantity is read from the trace
// (PipelineState) and from pointsPerInterval as the backend serves it; nothing
// here knows a batch count or a minute.
import type { PipelineState, PlatformRegion, RegionKind } from "./types";

// --- quantities -------------------------------------------------------------

// Five-minute batches waiting on the customer's side at this step.
export function batches(state: PipelineState | null | undefined, pointsPerInterval: number): number {
  if (!state || !(pointsPerInterval > 0)) return 0;
  return Math.round(state.backlogPoints / pointsPerInterval);
}

// Batches that crossed the link on this step: the step empties a backlog, and
// its own rise in dataPoints says how much arrived.
export function delivered(
  prev: PipelineState | null | undefined,
  state: PipelineState | null | undefined,
  pointsPerInterval: number,
): { batches: number; points: number } {
  const none = { batches: 0, points: 0 };
  if (!prev || !state || !(pointsPerInterval > 0)) return none;
  if (!(prev.backlogPoints > 0) || state.backlogPoints !== 0) return none;
  const points = state.dataPoints - prev.dataPoints;
  if (!(points > 0)) return none;
  return { batches: Math.round(points / pointsPerInterval), points };
}

// The score is withheld: the trace says so, not the colour of a block.
export function withheld(state: PipelineState): boolean {
  return state.scoreState !== "fresh";
}

// --- the pile ---------------------------------------------------------------

export interface Notch {
  x: number;
  y: number;
  w: number;
  h: number;
  // Batches this notch stands for: 1, or up to `group` once the pile folds.
  count: number;
}

export interface Pile {
  total: number;
  folded: boolean;
  notches: Notch[]; // bottom first: the oldest batch is at the bottom
  top: number; // y of the top edge of the top notch (= bottom when empty)
}

export interface PileBox {
  x: number; // left edge of the column
  w: number; // column width
  bottom: number; // y the pile stands on
  maxH: number; // height it may never exceed
}

export const FOLD_ABOVE = 12;
export const GROUP = 6;
const SINGLE = { h: 0.62, gap: 0.26 };
const GROUPED = { h: 1.5, gap: 0.4 };

// n batches as a column of notches inside `box`. Up to `foldAbove` each batch
// is one notch; past that the column folds into groups of `group` (the last
// group may be short) so it never outgrows the gap it is drawn in. If even the
// folded column is too tall, every notch shrinks by the same factor.
export function pileLayout(
  n: number,
  box: PileBox,
  foldAbove: number = FOLD_ABOVE,
  group: number = GROUP,
): Pile {
  const total = Math.max(0, Math.floor(n));
  if (total === 0) return { total: 0, folded: false, notches: [], top: box.bottom };
  const folded = total > foldAbove;
  const counts: number[] = [];
  if (folded) {
    for (let left = total; left > 0; left -= group) counts.push(Math.min(group, left));
  } else {
    for (let i = 0; i < total; i += 1) counts.push(1);
  }
  const size = (c: number) =>
    folded ? SINGLE.h + ((GROUPED.h - SINGLE.h) * (c - 1)) / (group - 1) : SINGLE.h;
  const gap = folded ? GROUPED.gap : SINGLE.gap;
  const natural = counts.reduce((sum, c) => sum + size(c), 0) + gap * (counts.length - 1);
  const k = natural > box.maxH ? box.maxH / natural : 1;
  const notches: Notch[] = [];
  let y = box.bottom;
  counts.forEach((c, i) => {
    const h = size(c) * k;
    y -= h;
    notches.push({ x: box.x, y, w: box.w, h, count: c });
    if (i < counts.length - 1) y -= gap * k;
  });
  return { total, folded, notches, top: y };
}

// Where the two columns stand: in the gap between the gateway and cloud ingest
// blocks, just above the link's cross, 0.6 clear of each block (a lit block's
// outline is thicker). The top 2.2 units of the blocks' height stay free for
// the fold count, clear of the break label drawn over the blocks. Coordinates
// are the map's own; the SVG scales as a whole, so what clears here clears at
// every screen size.
export interface GapGeometry {
  left: number; // the gateway's right edge
  right: number; // cloud ingest's left edge
  cx: number;
  linkY: number;
  top: number; // the higher of the two blocks' top edges
  below: number; // the lower of the two blocks' bottom edges
  colW: number;
  customer: PileBox;
  cloud: PileBox;
}

type Box = Pick<PlatformRegion, "x" | "y" | "w" | "h">;

export function gapGeometry(gw: Box, ing: Box, margin: number): GapGeometry {
  const left = gw.x + margin + gw.w;
  const right = ing.x + margin;
  const colW = Math.max(0.4, Math.min(1.3, (right - left) / 2 - 0.7));
  const linkY = gw.y + margin + gw.h / 2;
  const top = Math.min(gw.y, ing.y) + margin;
  const box = { w: colW, bottom: linkY - 1.6, maxH: linkY - 1.6 - (top + 2.2) };
  return {
    left,
    right,
    cx: (left + right) / 2,
    linkY,
    top,
    below: Math.max(gw.y + gw.h, ing.y + ing.h) + margin,
    colW,
    customer: { ...box, x: left + 0.6 },
    cloud: { ...box, x: right - 0.6 - colW },
  };
}

// --- data age ---------------------------------------------------------------

// The cloud-side blocks that go stale when nothing arrives.
export const CLOUD_KINDS: readonly RegionKind[] = ["ingest", "analytics", "insight"];

export interface AgeTag {
  id: string;
  minutes: number;
  withheld: boolean;
}

export function ageTags(
  state: PipelineState | null | undefined,
  regions: readonly PlatformRegion[],
): AgeTag[] {
  if (!state || !(state.minutesWithoutData > 0)) return [];
  return regions
    .filter((r) => CLOUD_KINDS.includes(r.kind))
    .map((r) => ({ id: r.id, minutes: state.minutesWithoutData, withheld: withheld(state) }));
}

function hours(minutes: number): string {
  const h = minutes / 60;
  return Number.isInteger(h) ? String(h) : h.toFixed(1);
}

// Two short lines, so the tag fits a block 13 units wide. Levels 1 and 2 count
// in hours once there is an hour to count; 5 is the bare quantity.
export function ageText(minutes: number, level: number): [string, string] {
  if (level >= 5) return ["staleness", `${minutes} min`];
  if (level <= 2) {
    if (minutes >= 60) return ["newest data", `${hours(minutes)} ${minutes === 60 ? "hour" : "hours"} old`];
    return ["newest data", `${minutes} ${minutes === 1 ? "minute" : "minutes"} old`];
  }
  return ["newest data", `${minutes} min old`];
}

// --- words ------------------------------------------------------------------

const n = (x: number) => x.toLocaleString("en-US");

// Under the pile. The second line is the caveat the trace's own prose makes:
// it stays at every level, or the picture promises more than the product.
export function pileCaption(points: number, level: number): [string, string] {
  const first =
    level >= 5 ? `${n(points)} points queued, customer side` : `${n(points)} measurements waiting on this side`;
  const second =
    level <= 2
      ? "made-up numbers: a real system may keep less"
      : level >= 5
        ? "illustrative; real retention varies by product"
        : "illustrative: a real system may keep less";
  return [first, second];
}

export function deliveredCaption(batchCount: number, points: number, level: number): [string, string] {
  const unit = level >= 5 ? "points" : "measurements";
  const first = `${n(batchCount)} ${batchCount === 1 ? "batch" : "batches"} delivered (${n(points)} ${unit})`;
  return [first, pileCaption(points, level)[1]];
}

// For the map's accessible name of the new marks.
export function describeBacklog(
  prev: PipelineState | null | undefined,
  state: PipelineState | null | undefined,
  pointsPerInterval: number,
): string {
  if (!state) return "";
  const parts: string[] = [];
  const waiting = batches(state, pointsPerInterval);
  if (waiting > 0) {
    parts.push(`${n(waiting)} ${waiting === 1 ? "batch" : "batches"} waiting on the customer's side`);
  }
  if (state.minutesWithoutData > 0) {
    const m = state.minutesWithoutData;
    parts.push(`the cloud's newest data is ${n(m)} ${m === 1 ? "minute" : "minutes"} old`);
  }
  const d = delivered(prev, state, pointsPerInterval);
  if (d.batches > 0) parts.push(`${n(d.batches)} batches delivered to the cloud`);
  if (parts.length === 0) return "";
  const s = parts.join("; ");
  return s.charAt(0).toUpperCase() + s.slice(1) + " (illustrative; a real system may keep less).";
}
