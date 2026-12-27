// Pure geometry and wording for the fill gauge under each node pool and the
// heal-line tick on it. Every figure comes from /api/heal; nothing here
// works out a capacity.

import type { PoolHeal } from "./types";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Gauge {
  track: Box;
  fill: Box;
  // The heal line: a vertical tick at this x, from y1 to y2.
  tickX: number;
  tickY1: number;
  tickY2: number;
  over: boolean;
  name: string;
}

const GAUGE_H = 0.56;
// The gap between a pool bar and its nodes is one map unit; the gauge sits
// in the middle of it.
const GAUGE_DROP = 0.22;
const TICK_OVERHANG = 0.16;

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/** A sentence for the gauge: how full, where the line is, which side. */
export function gaugeName(h: PoolHeal): string {
  const full = `${h.model} pool: ${h.usedTb} TB in use of ${h.usableTb} usable.`;
  const line = ` Heal line at ${h.healLineTb} TB (${h.healLinePercent}% of usable).`;
  const side =
    h.healMarginTb < 0
      ? ` ${Math.abs(h.healMarginTb)} TB over: it could not re-protect after losing a node.`
      : ` ${h.healMarginTb} TB under: it could re-protect after losing a node.`;
  return full + line + side + " The line is this twin's estimate, a best case.";
}

/** The gauge under a pool bar: full width is the pool's usable space. Null
 *  for a group of nodes that is not a pool yet. */
export function healGauge(bar: Box, h: PoolHeal): Gauge | null {
  if (!h.provisioned || h.usableTb <= 0) return null;
  const track = { x: bar.x, y: bar.y + bar.h + GAUGE_DROP, w: bar.w, h: GAUGE_H };
  const used = clamp01(h.usedTb / h.usableTb);
  return {
    track,
    fill: { ...track, w: track.w * used },
    tickX: track.x + track.w * clamp01(h.healLinePercent / 100),
    tickY1: track.y - TICK_OVERHANG,
    tickY2: track.y + track.h + TICK_OVERHANG,
    over: h.healMarginTb < 0,
    name: gaugeName(h),
  };
}

/** The telemetry row: can every pool lose a node and heal? */
export function healVerdict(
  pools: readonly PoolHeal[],
  worstPoolId: string,
  worstMarginTb: number,
): string {
  const worst = pools.find((p) => p.poolId === worstPoolId);
  const who = worst ? `${worst.model} pool` : "one pool";
  return worstMarginTb < 0
    ? `no: ${who} ${Math.abs(worstMarginTb)} TB over`
    : `yes: ${who} ${worstMarginTb} TB under`;
}
