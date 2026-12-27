// Pure helpers for the per-frame settle strip (DCI-313). Every number is the
// backend's (app/lcsettle.py); this file only words and places them.
import type { LcSettleFrame, LcSettleModel, LcSettlePolicyRun } from "./types.ts";

export const TRANSITION_LABELS: Record<string, string> = {
  "0-63": "Black to dark grey (0 to 63)",
  "63-127": "Dark to mid grey (63 to 127)",
  "0-255": "Black to white",
  "255-0": "White to black",
};

/** The rows of one policy that belong to the frames on screen. */
export function rowsInStep(run: LcSettlePolicyRun, indices: number[]): LcSettleFrame[] {
  const keep = new Set(indices);
  return run.frames.filter((f) => keep.has(f.index));
}

/** One scale for a whole run, so steps compare: the largest smear with settle. */
export function scaleMax(model: Pick<LcSettleModel, "policies">): number {
  return Math.max(1, ...model.policies.flatMap((p) => p.frames.map((f) => f.blurWithSettlePx)));
}

/** Bar width for a pixel figure on a track ``width`` wide. */
export function barWidth(px: number, max: number, width: number): number {
  return Math.max(0, Math.min(width, (px / max) * width));
}

/** The sentence for one frame. */
export function frameReading(f: LcSettleFrame): string {
  const settle = f.pixelSettleMs >= 20 ? f.pixelSettleMs.toFixed(0) : f.pixelSettleMs.toFixed(1);
  const where = f.settledInHold ? "inside its hold" : "after the next scan";
  const over =
    f.overshootOfWhite >= 0.05 ? `, overshooting by ${f.overshootOfWhite.toFixed(1)}% of white` : "";
  return `Frame ${f.index + 1}: held ${f.holdMs.toFixed(2)} ms, settles in ${settle} ms, ${where}${over}.`;
}

/** The whole-run line under the bars: frames settled in hold per policy. */
export function runSummary(model: Pick<LcSettleModel, "policies">): string {
  const n = model.policies[0]?.frames.length ?? 0;
  return model.policies
    .map((p) => `${p.label}: ${p.framesSettledInHold} of ${n} settle inside the hold`)
    .join("; ");
}
