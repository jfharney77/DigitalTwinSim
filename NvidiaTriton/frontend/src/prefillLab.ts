// Pure helpers for the prefill lab and the utilisation control on #generate
// (DCI-303). The backend (backend/app/prefill_lab.py) computes every figure
// and grades; this file only shapes the request and words the answer.

import type { PrefillAttempt, PrefillMode, PrefillOutcome } from "./types";

// The twin's own utilisation estimate, and the range the control offers. The
// bounds mirror the backend's PrefillAttempt model, which enforces them.
export const TWIN_MFU = 0.6;
export const MFU_MIN = 0.2;
export const MFU_MAX = 0.9;

export const MODES: { mode: PrefillMode; label: string }[] = [
  { mode: "whole", label: "Whole prompt in one step" },
  { mode: "chunked", label: "Chunked beside decode" },
  { mode: "split", label: "Split onto prefill GPUs" },
];

// A mode change keeps the reader's prompt, slots and mu, and resets only what
// the new mode reads: a chunk for chunked, the two GPU counts for split.
export function withMode(a: PrefillAttempt, mode: PrefillMode): PrefillAttempt {
  if (mode === "split")
    return {
      ...a,
      mode,
      chunkTokens: null,
      decodeGpus: a.mode === "split" ? a.decodeGpus : 2,
      prefillGpus: a.mode === "split" ? a.prefillGpus : 3,
    };
  return { ...a, mode, chunkTokens: mode === "chunked" ? a.chunkTokens : null, decodeGpus: 1, prefillGpus: 0 };
}

// Clamp a typed number into an input's range; an empty or broken field keeps
// the previous value.
export function clampInt(raw: string, min: number, max: number, previous: number): number {
  const v = Number.parseInt(raw, 10);
  if (!Number.isFinite(v)) return previous;
  return Math.min(max, Math.max(min, v));
}

const f = (x: number, d: number) =>
  x.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });

// One sentence for the outcome, against the reader's gap target.
export function outcomeLine(o: PrefillOutcome, targetMs: number): string {
  if (o.requestsPerSPerGpu === 0) return "Nothing is served: this configuration has nowhere to run a request.";
  const gap =
    o.slowestGapMs <= targetMs
      ? `The slowest gap, ${f(o.slowestGapMs, 2)} ms, meets ${targetMs} ms`
      : `The slowest gap, ${f(o.slowestGapMs, 2)} ms, misses ${targetMs} ms`;
  const bound = o.computeBound ? "arithmetic sets the step" : "memory time sets the step";
  return `${gap}; ${bound}. ${f(o.requestsPerSPerGpu, 2)} requests a second per GPU over ${o.gpus} GPU${o.gpus === 1 ? "" : "s"}, limited by ${o.limitedBy}.`;
}
