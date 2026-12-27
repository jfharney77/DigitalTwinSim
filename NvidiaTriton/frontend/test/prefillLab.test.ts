import assert from "node:assert/strict";
import { test } from "node:test";
import { clampInt, outcomeLine, withMode, TWIN_MFU, MFU_MIN, MFU_MAX } from "../src/prefillLab.ts";
import type { PrefillAttempt, PrefillOutcome } from "../src/types.ts";

const start: PrefillAttempt = {
  mode: "chunked", promptTokens: 4096, batch: 32, chunkTokens: null, decodeGpus: 1, prefillGpus: 0, mfu: 0.6,
};

// Served by POST /api/prefill/attempt for {batch: 24} (backend/app/prefill_lab.py).
const ref: PrefillOutcome = {
  attempt: { ...start, batch: 24 }, gpus: 1, memoryMs: 8.75, needTokensPerStep: 372.4,
  freeTokensPerStep: 134, budgetTokensPerStep: 372.4, promptTokensPerStep: 372.4,
  hiddenLimitTokens: 1800, computeBound: true, meanGapMs: 11.355, slowestGapMs: 11.355,
  requestsPerS: 8.006, requestsPerSPerGpu: 8.006, prefillMs: 117.8, loneFirstTokenMs: 124.9,
  limitedBy: "decode slots",
};

test("the twin's mu sits inside the control's range", () => {
  assert.ok(MFU_MIN < TWIN_MFU && TWIN_MFU < MFU_MAX);
});

test("switching to split brings in a pool and drops the chunk", () => {
  const s = withMode({ ...start, chunkTokens: 300 }, "split");
  assert.equal(s.mode, "split");
  assert.equal(s.chunkTokens, null);
  assert.deepEqual([s.decodeGpus, s.prefillGpus], [2, 3]);
  assert.equal(s.mfu, 0.6);
  assert.equal(s.promptTokens, 4096);
});

test("leaving split goes back to one GPU, and only chunked keeps a chunk", () => {
  const s = withMode({ ...start, mode: "split", decodeGpus: 5, prefillGpus: 7 }, "chunked");
  assert.deepEqual([s.decodeGpus, s.prefillGpus], [1, 0]);
  assert.equal(withMode({ ...start, chunkTokens: 300 }, "chunked").chunkTokens, 300);
  assert.equal(withMode({ ...start, chunkTokens: 300 }, "whole").chunkTokens, null);
});

test("split to split keeps the reader's pool", () => {
  const s = withMode({ ...start, mode: "split", decodeGpus: 5, prefillGpus: 7 }, "split");
  assert.deepEqual([s.decodeGpus, s.prefillGpus], [5, 7]);
});

test("typed numbers are clamped, and a broken field keeps its value", () => {
  assert.equal(clampInt("200", 0, 128, 32), 128);
  assert.equal(clampInt("-3", 0, 128, 32), 0);
  assert.equal(clampInt("", 0, 128, 32), 32);
  assert.equal(clampInt("24", 0, 128, 32), 24);
});

test("the outcome line says met or missed against the target", () => {
  assert.match(outcomeLine(ref, 12), /11\.36 ms, meets 12 ms; arithmetic sets the step\. 8\.01 requests a second per GPU over 1 GPU, limited by decode slots/);
  assert.match(outcomeLine({ ...ref, slowestGapMs: 15.14 }, 12), /misses 12 ms/);
  assert.match(outcomeLine({ ...ref, gpus: 12 }, 12), /over 12 GPUs/);
  assert.match(outcomeLine({ ...ref, requestsPerSPerGpu: 0 }, 12), /Nothing is served/);
});
