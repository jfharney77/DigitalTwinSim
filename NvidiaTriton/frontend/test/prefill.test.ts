import assert from "node:assert/strict";
import { test } from "node:test";
import { decide, decisionLabel, runLabel, TARGETS_MS, DEFAULT_TARGET_MS } from "../src/prefill.ts";

// The served 512-, 2,048- and 4,096-token rows (backend/app/prefill.py), to
// two decimals.
const r512 = { memoryMs: 5.58, chunkedStepMs: 5.58, splitStepMs: 5.58, prefillGpusPerDecodeGpu: 0.3 };
const r2048 = { memoryMs: 7.51, chunkedStepMs: 7.78, splitStepMs: 7.51, prefillGpusPerDecodeGpu: 0.92 };
const r4096 = { memoryMs: 10.07, chunkedStepMs: 15.14, splitStepMs: 10.07, prefillGpusPerDecodeGpu: 1.42 };

test("a prompt that hides under the memory time is chunked at any target it can meet", () => {
  assert.equal(decide(r512, 6), "chunk");
  assert.equal(decide(r512, 5), "neither");
});

test("between the memory time and the chunked step, split", () => {
  assert.equal(decide(r4096, 12), "split");
  assert.equal(decide(r4096, 16), "chunk");
  assert.equal(decide(r4096, 8), "neither");
  assert.equal(decide(r2048, 7.6), "split");
});

test("the boundary belongs to the cheaper choice", () => {
  assert.equal(decide(r4096, 15.14), "chunk");
  assert.equal(decide(r4096, 10.07), "split");
});

test("labels say what to buy", () => {
  assert.equal(decisionLabel(r4096, 12, 32), "Split: 1.42 prefill GPUs per decode GPU");
  assert.equal(decisionLabel(r4096, 8, 32), "Neither at 32 sequences");
  assert.equal(decisionLabel(r512, 12, 32), "Chunk");
});

test("the default target is one of the buttons", () => {
  assert.ok(TARGETS_MS.includes(DEFAULT_TARGET_MS));
});

test("run labels", () => {
  const base = { decodeGpus: 1, prefillGpus: 0, promptTokens: 512 };
  assert.equal(runLabel({ ...base, mode: "chunked", chunkBudget: null }), "Chunked");
  assert.equal(runLabel({ ...base, mode: "chunked", chunkBudget: 63 }), "Chunked, 63 tokens a step");
  assert.equal(runLabel({ ...base, mode: "whole", chunkBudget: 512 }), "Whole prompt in one step");
  assert.equal(
    runLabel({ mode: "split", decodeGpus: 3, prefillGpus: 1, chunkBudget: null, promptTokens: 512 }, true),
    "Split, 3 decode + 1 prefill, cache over NVLink",
  );
});
