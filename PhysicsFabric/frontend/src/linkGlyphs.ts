// Layout arithmetic for what FabricView draws on a link (DCI-106): the queue
// bead, the gray link's hatch and the flow ticks on the worst link. Pure
// functions of the engine's numbers, so they can be tested without a DOM.
// The mappings are cosmetic; every number they read comes from the trace.

export const BEAD_MIN = 0.35;
export const BEAD_MAX = 2.0;

/** Bead radius in map units for a queue multiplier: 0.35 + 0.45 log2(mult),
 *  clamped to 0.35..2.0. An idle link (x1) gets the smallest bead, each
 *  doubling adds 0.45, and x10 (just past the knee) is about 1.85. */
export function beadRadius(mult: number): number {
  if (!Number.isFinite(mult) || mult <= 1) return BEAD_MIN;
  return Math.min(BEAD_MAX, Math.max(BEAD_MIN, BEAD_MIN + 0.45 * Math.log2(mult)));
}

export const HATCH_WIDE = 3.0;
export const HATCH_TIGHT = 0.6;
const FLR_LOW = 1e-6;
const FLR_HIGH = 1e-2;

/** Distance between hatch marks in map units for a frame loss ratio: 3.0 at
 *  1e-6 or less, 0.6 at 1e-2 or more, linear in log10 between. Null when the
 *  link has no loss figure or loses nothing: a healthy link has no hatch. */
export function hatchSpacing(frameLossRatio: number | null | undefined): number | null {
  if (frameLossRatio == null || !Number.isFinite(frameLossRatio) || frameLossRatio <= 0) return null;
  const lg = Math.log10(Math.min(FLR_HIGH, Math.max(FLR_LOW, frameLossRatio)));
  const f = (lg - Math.log10(FLR_LOW)) / (Math.log10(FLR_HIGH) - Math.log10(FLR_LOW));
  return HATCH_WIDE - f * (HATCH_WIDE - HATCH_TIGHT);
}

export interface Segment {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

/** Hatch marks along a link: short strokes at 45 degrees to the link's own
 *  direction, one every `spacing` units, each reaching `reach` units to either
 *  side. Measured against the link, so the hatch reads the same at any slope. */
export function hatchMarks(link: Segment, spacing: number, reach = 0.8): Segment[] {
  const dx = link.x2 - link.x1;
  const dy = link.y2 - link.y1;
  const len = Math.hypot(dx, dy);
  if (!(len > 0) || !(spacing > 0)) return [];
  const ux = dx / len;
  const uy = dy / len;
  // Along plus across: a 45 degree slant.
  const sx = (ux - uy) * reach;
  const sy = (uy + ux) * reach;
  const marks: Segment[] = [];
  for (let d = spacing / 2; d < len; d += spacing) {
    const cx = link.x1 + ux * d;
    const cy = link.y1 + uy * d;
    marks.push({ x1: cx - sx, y1: cy - sy, x2: cx + sx, y2: cy + sy });
  }
  return marks;
}

export interface FlowTicks {
  /** Ticks to draw: flows on the worst link, capped at `maxTicks`. */
  ticks: number;
  /** Flows on the worst link, as the engine expects them. */
  flows: number;
  /** "+n" when the flows pass the cap, otherwise null. */
  more: string | null;
  /** Where the fair-share bracket ends, in ticks. */
  bracket: number;
  /** True when every tick drawn falls inside the bracket. */
  inside: boolean;
}

/** One tick per flow the hash put on the worst link, against a bracket at the
 *  fair share. The flows are what that link carries now: the fair count times
 *  one plus the live imbalance, which is the static hash's `worstLinkFlows`
 *  until adaptive routing rebalances it. Past `maxTicks` the ticks stop, a
 *  "+n" label carries the rest, and the bracket keeps its proportion. */
export function flowTicks(
  ecmp: { fairFlows: number; worstLinkFlows: number; imbalance: number; imbalanceStatic: number } | null | undefined,
  maxTicks = 12,
): FlowTicks | null {
  if (!ecmp || !(ecmp.fairFlows > 0)) return null;
  const carried =
    ecmp.imbalance === ecmp.imbalanceStatic
      ? ecmp.worstLinkFlows
      : ecmp.fairFlows * (1 + ecmp.imbalance);
  const flows = Math.max(0, Math.round(carried));
  const ticks = Math.min(flows, maxTicks);
  const over = flows - ticks;
  const bracket =
    flows <= maxTicks ? Math.min(ecmp.fairFlows, maxTicks) : (maxTicks * ecmp.fairFlows) / carried;
  return {
    ticks,
    flows,
    more: over > 0 ? `+${over}` : null,
    bracket,
    inside: ticks <= bracket + 0.5,
  };
}
