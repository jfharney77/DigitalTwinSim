// Pure helpers for the row map and the fabric card: where each cage and each
// link sits, the sums behind the design table, and the words for a spine's
// state. No React, no DOM, so `npm test` (node --test) can run them.
import type { SpineState } from "./types.ts";

export const SPINE_PORTS = 32;
export const LEAF_UPLINKS = 4;
export const LEAF_DOWN_GBPS = 1200;
export const PORT_GBPS = 100;
export const LEAF_SERVER_PORTS = 48;

export interface Design {
  spines: number;
  links: number;
  leaves: number;
  serverPorts: number;
  // A leaf's uplink with every spine up, and with one away.
  upGbps: number;
  upGbpsOneDown: number;
  ratio: number;
  ratioOneDown: number;
  shareLostPct: number;
}

// The same sums as backend/app/fabric.py::design. Spines must divide the
// leaf's four uplinks evenly; anything else returns null.
export function design(spines: number): Design | null {
  if (spines < 1 || LEAF_UPLINKS % spines !== 0) return null;
  const links = LEAF_UPLINKS / spines;
  const leaves = Math.floor(SPINE_PORTS / links);
  const upGbps = LEAF_UPLINKS * PORT_GBPS;
  const upGbpsOneDown = (spines - 1) * links * PORT_GBPS;
  return {
    spines,
    links,
    leaves,
    serverPorts: leaves * LEAF_SERVER_PORTS,
    upGbps,
    upGbpsOneDown,
    ratio: LEAF_DOWN_GBPS / upGbps,
    ratioOneDown: upGbpsOneDown > 0 ? LEAF_DOWN_GBPS / upGbpsOneDown : 0,
    shareLostPct: 100 / spines,
  };
}

// "3:1", "1.5:1"; no uplink, no ratio.
export function ratioText(ratio: number): string {
  if (!(ratio > 0)) return "cut off";
  return `${Number(ratio.toFixed(2))}:1`;
}

// Milliseconds `senders` ports at full rate into one port of the same speed
// take to fill `share` of a buffer of `bufferMb` decimal megabytes. The port
// drains one sender's worth, so the queue grows at (senders - 1) x rate.
// The same sum as backend/app/fabric.py::incast_ms.
export function incastMs(bufferMb: number, share: number, senders: number, gbps = PORT_GBPS): number {
  const excessBitsPerMs = (senders - 1) * gbps * 1e6;
  if (excessBitsPerMs <= 0) return Infinity;
  return (bufferMb * 8e6 * share) / excessBitsPerMs;
}

export function spineBadge(state: SpineState, used: number): string {
  if (state === "absent") return "not fitted";
  if (state === "dark") return "not powered";
  if (state === "reloading") return "reloading";
  if (state === "failed") return "failed";
  return `${used} of ${SPINE_PORTS} ports used`;
}

export interface Cage {
  index: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

// 32 QSFP28 cages in two rows of sixteen, in the lower part of a spine box.
export function spineCages(x: number, y: number, w: number, h: number): Cage[] {
  const cols = SPINE_PORTS / 2;
  const pad = 0.9;
  const pitch = (w - 2 * pad) / cols;
  const cw = pitch * 0.72;
  const ch = Math.min(1.5, h * 0.12);
  const top = y + h - 2 * ch - 1.6;
  const out: Cage[] = [];
  for (let i = 0; i < SPINE_PORTS; i += 1) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    out.push({
      index: i,
      x: x + pad + col * pitch + (pitch - cw) / 2,
      y: top + row * (ch + 0.5),
      w: cw,
      h: ch,
    });
  }
  return out;
}

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// Where pair `index` (0-based, of `count`) lands on the bottom edge of a
// spine: the pairs spread evenly along it, in order.
export function landing(spine: Box, index: number, count: number): { x: number; y: number } {
  return { x: spine.x + ((index + 0.5) / count) * spine.w, y: spine.y + spine.h };
}

// The polyline from a pair up to a spine. A pair in the top row leaves from
// its top edge. A pair in a lower row first steps into the gap at its left so
// the line passes between the boxes above it, not across them.
export function linkPoints(
  pair: Box,
  spine: Box,
  index: number,
  count: number,
  topRowY: number,
  spineSlot: number,
  spineCount: number,
): string {
  const end = landing(spine, index, count);
  const fan = (spineSlot - (spineCount - 1) / 2) * 0.45;
  const startX = pair.x + pair.w / 2 + fan;
  if (pair.y <= topRowY + 0.01) {
    return `${fmt(startX)},${fmt(pair.y)} ${fmt(end.x)},${fmt(end.y)}`;
  }
  const gapX = pair.x - 0.6 + fan * 0.5;
  const turnY = pair.y - 1.5;
  return [
    `${fmt(startX)},${fmt(pair.y)}`,
    `${fmt(startX)},${fmt(turnY)}`,
    `${fmt(gapX)},${fmt(turnY)}`,
    `${fmt(gapX)},${fmt(topRowY - 1)}`,
    `${fmt(end.x)},${fmt(end.y)}`,
  ].join(" ");
}

function fmt(v: number): string {
  return String(Math.round(v * 100) / 100);
}

const LETTERS = ["A", "B", "C", "D"];

// One sentence for a screen reader: what the four spine positions are doing.
export function describeSpines(states: SpineState[], used: number): string {
  return states
    .map((s, i) => `Spine ${LETTERS[i] ?? i + 1}: ${spineBadge(s, used)}`)
    .join(". ");
}

export function fmtMs(ms: number): string {
  return Number.isFinite(ms) ? `${ms.toFixed(2)} ms` : "never";
}
