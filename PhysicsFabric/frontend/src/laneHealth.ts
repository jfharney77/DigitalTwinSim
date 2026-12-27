import type { LaneAction, LaneCause, LaneHealth } from "./types";

// DCI-348: the lane table's small arithmetic and wording. Pure, so Vitest
// can read it without a DOM.

export const CAUSE_LABEL: Record<LaneCause, string> = {
  healthy: "healthy",
  wearing: "wearing",
  rapid: "rapid degradation",
  past_headroom: "past headroom",
  path_loss: "path loss",
  receiver: "receiver side",
  unexplained: "unexplained",
};

export const ACTION_LABEL: Record<LaneAction, string> = {
  none: "nothing to do",
  watch: "watch",
  swap_next_window: "swap in the next window",
  clean: "clean the connector",
  drain_now: "drain now",
};

/** A sparkline path for daily values, scaled to its own range (at least
 *  `minSpan` wide, so a flat lane draws flat and not as amplified noise). */
export function sparkPath(values: number[], w: number, h: number, minSpan = 6, pad = 2): string {
  if (values.length < 2) return "";
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const span = Math.max(hi - lo, minSpan);
  const base = (hi + lo) / 2 - span / 2;
  return values
    .map((v, i) => {
      const x = pad + (i / (values.length - 1)) * (w - 2 * pad);
      const y = h - pad - ((v - base) / span) * (h - 2 * pad);
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

/** The lane the table opens on: the first one that asks for a swap or a
 *  drain, else the first that is not healthy, else the first. */
export function firstToRead(lanes: LaneHealth[]): string | null {
  if (lanes.length === 0) return null;
  const urgent = lanes.find((l) => l.verdict.action === "swap_next_window" || l.verdict.action === "drain_now");
  const odd = lanes.find((l) => l.verdict.cause !== "healthy");
  return (urgent ?? odd ?? lanes[0]).id;
}

/** One sentence for a screen reader: what the sparkline shows. */
export function sparkDescription(lane: LaneHealth): string {
  const rise = lane.trends.biasRisePct;
  const shape =
    lane.trends.bias === "curving" ? "and bends upward"
    : lane.trends.bias === "pinned" ? "and sits at its ceiling"
    : lane.trends.bias === "up" ? "and rises steadily"
    : "and stays flat";
  return `Corrected laser bias on ${lane.label}: ${rise >= 0 ? "up" : "down"} ${Math.abs(rise).toFixed(1)}% over the record ${shape}.`;
}

export function percent(p: number | null): string {
  if (p === null) return "n/a";
  if (p > 0 && p < 0.001) return "under 0.1%";
  return `${(100 * p).toFixed(p < 0.1 && p > 0 ? 1 : 0)}%`;
}

/** A change in dB to two places, without a negative zero. */
export function db(v: number): string {
  return Math.abs(v) < 0.005 ? "0.00" : v.toFixed(2);
}
