// DCI-266: layout for the turn strip and the memory bars. Pure, so the
// drawing's proportions can be tested without a browser.
import type { PairPhase, TokenStrip } from "./types";

export interface LaidSegment {
  who: "a" | "b" | "cable";
  ms: number;
  x: number;
  w: number;
}

/** Segments laid end to end; the last one closes the row exactly. */
export function layStrip(strip: TokenStrip, pxPerMs: number): LaidSegment[] {
  let x = 0;
  return strip.segments.map((s) => {
    const laid = { who: s.who, ms: s.ms, x, w: s.ms * pxPerMs };
    x += laid.w;
    return laid;
  });
}

const total = (strip: TokenStrip) => strip.segments.reduce((sum, s) => sum + s.ms, 0);

/** Share of one token a segment owner is busy, 0 to 1. */
export function share(strip: TokenStrip, who: "a" | "b" | "cable"): number {
  const busy = strip.segments.reduce((sum, s) => sum + (s.who === who ? s.ms : 0), 0);
  return busy / total(strip);
}

const WHO = { a: "unit 1", b: "unit 2", cable: "cable" } as const;

export function stripText(strip: TokenStrip): string {
  const parts = strip.segments.map((s) => `${WHO[s.who]} ${s.ms.toFixed(1)} ms`).join(", ");
  const idle = strip.segments.some((s) => s.who === "b")
    ? `; each unit idle ${Math.round((1 - share(strip, "a")) * 100)}% of the token`
    : "";
  return `${parts}${idle}; ${strip.tokensPerSecond} tokens/s`;
}

/** Which row is lit at a phase, or null when the strip is not drawn. */
export function stripRow(phase: PairPhase): "single" | "pair" | null {
  if (phase === "single") return "single";
  return phase === "decode" || phase === "steady" ? "pair" : null;
}

export function barsShown(phase: PairPhase): boolean {
  return ["fits", "refused", "cable", "split"].includes(phase);
}

/** One unit's memory, GB: weights, what is left for a model, the reserve. */
export function memoryParts(weightsGb: number, unitGb: number, reserveGb: number) {
  return { weights: weightsGb, free: unitGb - reserveGb - weightsGb, reserve: reserveGb };
}
