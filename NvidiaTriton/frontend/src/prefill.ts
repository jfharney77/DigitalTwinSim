// Pure helpers for the prefill panel on #generate (DCI-303). The backend
// (backend/app/prefill.py) computes every figure; this file only reads a
// served row against the reader's token-gap target and names things.

export interface PrefillRowLike {
  memoryMs: number;
  chunkedStepMs: number;
  splitStepMs: number;
  prefillGpusPerDecodeGpu: number;
}

export type Decision = "chunk" | "split" | "neither";

// The targets offered, in milliseconds between one user's tokens.
export const TARGETS_MS = [6, 8, 12, 16, 32];
export const DEFAULT_TARGET_MS = 12;

// Chunk if one GPU doing both meets the target. Otherwise split if a decode
// pool that is never interrupted meets it. Otherwise neither does at this
// many sequences a GPU.
export function decide(row: PrefillRowLike, targetMs: number): Decision {
  if (row.chunkedStepMs <= targetMs) return "chunk";
  if (row.splitStepMs <= targetMs) return "split";
  return "neither";
}

export function decisionLabel(row: PrefillRowLike, targetMs: number, batch: number): string {
  const d = decide(row, targetMs);
  if (d === "chunk") return "Chunk";
  if (d === "split")
    return `Split: ${row.prefillGpusPerDecodeGpu.toFixed(2)} prefill GPUs per decode GPU`;
  return `Neither at ${batch} sequences`;
}

export interface PrefillRunLike {
  mode: string;
  decodeGpus: number;
  prefillGpus: number;
  chunkBudget: number | null;
  promptTokens: number;
}

export function runLabel(r: PrefillRunLike, fastLink = false): string {
  if (r.mode === "split")
    return `Split, ${r.decodeGpus} decode + ${r.prefillGpus} prefill${fastLink ? ", cache over NVLink" : ""}`;
  if (r.mode === "whole") return "Whole prompt in one step";
  if (r.chunkBudget === null) return "Chunked";
  return `Chunked, ${r.chunkBudget} tokens a step`;
}
