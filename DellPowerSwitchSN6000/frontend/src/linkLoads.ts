// Pure drawing helpers for the per-link loads (DCI-291). No React, no DOM:
// everything here is tested in linkLoads.test.ts.

export interface Line {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

// Today's hairline, and the widest a full link is drawn (anatomy units).
export const HAIRLINE = 0.25;
export const FULL_WIDTH = 1.6;
// A link at or above this is drawn in the busiest-link amber.
export const HOT_PERCENT = 90;

// Line weight and tone for a load in percent: the width is the load's share
// of the full width, and never thinner than the hairline the mesh was drawn
// with before loads existed. Proportional on purpose, so a link at 44 % is
// under half as wide as one at 98 % (an offset hairline would not be).
export function strokeFor(loadPct: number): { width: number; tone: number } {
  const tone = Math.min(1, Math.max(0, loadPct / 100));
  return { width: Math.max(HAIRLINE, FULL_WIDTH * tone), tone };
}

// The mesh's own grey at tone 0, rising to a light steel at tone 1. Amber is
// kept for the saturated link, so a busy line and a full one never look alike.
const COLD = [0x2b, 0x39, 0x50];
const WARM = [0xa9, 0xc1, 0xe6];
export const HOT_COLOUR = "#e8a33d";

export function toneColour(tone: number): string {
  const t = Math.min(1, Math.max(0, tone));
  const ch = COLD.map((c, i) => Math.round(c + (WARM[i] - c) * t));
  return `#${ch.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function colourFor(loadPct: number): string {
  return loadPct >= HOT_PERCENT ? HOT_COLOUR : toneColour(strokeFor(loadPct).tone);
}

// The uplinks into one leaf read as one demand: parts in spine order.
export function demandSplit(
  loads: Record<string, number>,
  leaf: string,
): { parts: { spine: string; pct: number }[]; total: number } {
  const parts = Object.entries(loads)
    .filter(([link]) => link.startsWith(`${leaf}:`))
    .map(([link, pct]) => ({ spine: link.split(":")[1], pct }))
    .sort((a, b) => a.spine.localeCompare(b.spine));
  return { parts, total: parts.reduce((sum, p) => sum + p.pct, 0) };
}

// The split bar: segments inside a frame that stands for `frameLinks` full
// links. The bar's length is the total, so the same demand is the same
// length however it is split.
export function splitBar(
  parts: { spine: string; pct: number }[],
  frame: { x: number; w: number },
  frameLinks = 2,
): { spine: string; pct: number; x: number; w: number }[] {
  const perPct = frame.w / (frameLinks * 100);
  let x = frame.x;
  return parts.map((p) => {
    const seg = { ...p, x, w: p.pct * perPct };
    x += seg.w;
    return seg;
  });
}

// A PFC pause mark: two short bars across the line, `along` of the way from
// the leaf end. Returned as the two bars' end points.
export function pauseMark(line: Line, along = 0.4, half = 0.9, gap = 0.45): Line[] {
  const dx = line.x2 - line.x1;
  const dy = line.y2 - line.y1;
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len;
  const uy = dy / len;
  const cx = line.x1 + dx * along;
  const cy = line.y1 + dy * along;
  return [-gap / 2, gap / 2].map((off) => {
    const mx = cx + ux * off;
    const my = cy + uy * off;
    return { x1: mx - uy * half, y1: my + ux * half, x2: mx + uy * half, y2: my - ux * half };
  });
}

export function pauseMarks(
  paused: string[],
  lineFor: (link: string) => Line | null,
): { link: string; bars: Line[] }[] {
  return paused.flatMap((link) => {
    const line = lineFor(link);
    return line ? [{ link, bars: pauseMark(line) }] : [];
  });
}

// "spine-s1" -> "spine 1"; "leaf-l2" -> "leaf 2".
function plain(id: string): string {
  return id.replace(/-[a-z](\d+)$/, " $1");
}

// The split bar's text equivalent, for the screen-reader description.
export function demandSentence(loads: Record<string, number>, leaf: string): string {
  const { parts, total } = demandSplit(loads, leaf);
  if (parts.length === 0) return "";
  const split = parts.map((p) => `${p.pct}% on ${plain(p.spine)}`).join(", ");
  return `demand ${total}% of a link: ${split}`;
}

export function pauseSentence(paused: string[]): string {
  if (paused.length === 0) return "";
  const names = paused.map((l) => plain(l.split(":")[0])).join(", ");
  return `senders paused on the uplinks from ${names} into ${plain(paused[0].split(":")[1])}`;
}
