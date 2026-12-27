// DCI-343: the frontend's reading of the decode-time model against the
// backend's own table. The fixture's `decode` block is saved from
// GET /api/decode by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  bandwidthGbS,
  barSegments,
  bytesPerTokenGb,
  percent,
  pxPerMs,
  tokenSplit,
} from "../src/decodeSplit.ts";
import type { DecodeInputs } from "../src/decodeSplit.ts";
import type { DecodeReport } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/kit.json", import.meta.url), "utf8"),
) as { decode: DecodeReport };
const D = FX.decode;
const INPUTS: DecodeInputs = {
  weightGb: D.model.weightGb.value,
  bytesScale: D.model.bytesScale.value,
  gSMhz: D.model.gSMhz.value,
  hSMhz: D.model.hSMhz.value,
  kvBytesPerCtxToken: D.model.kvBytesPerCtxToken.value,
};
const near = (a: number, b: number, tol: number, what: string) =>
  assert.ok(Math.abs(a - b) <= tol, `${what}: ${a} against ${b}`);

test("bandwidth is the backend's at each row's memory clock", () => {
  for (const r of D.rows) near(bandwidthGbS(r.memoryMaxMhz), r.bandwidthGbS, 0.05, r.modeId);
  near(bandwidthGbS(2133), 68.256, 1e-9, "2,133 MHz");
});

test("with no context each row splits as the backend says", () => {
  for (const r of D.rows) {
    const s = tokenSplit(r, INPUTS, 0);
    near(s.memoryMs, r.memoryMs, 0.011, `${r.modeId} memory`);
    near(s.gpuMs, r.gpuMs, 0.011, `${r.modeId} gpu`);
    near(s.cpuMs, r.cpuMs, 0.011, `${r.modeId} cpu`);
    near(s.totalMs, r.totalMs, 0.02, `${r.modeId} total`);
    assert.equal(s.rate.toFixed(1), r.rate.toFixed(1));
    near(s.memoryMs + s.gpuMs + s.cpuMs, s.totalMs, 1e-9, "sum");
  }
});

test("every context length of the backend's table is reproduced", () => {
  assert.deepEqual(D.contexts.map((c) => c.context), [0, 1024, 4096, 8192]);
  for (const c of D.contexts) {
    near(bytesPerTokenGb(INPUTS, c.context), c.bytesGb, 0.001, `bytes at ${c.context}`);
    for (const r of D.rows) {
      near(tokenSplit(r, INPUTS, c.context).rate, c.rates[r.modeId], 0.06, `${r.modeId} at ${c.context}`);
    }
  }
});

test("the 25 W row is one and a half times the 15 W row at any context", () => {
  const [low, high] = D.rows;
  assert.equal(low.modeId, "super-15w");
  assert.equal(high.modeId, "super-25w");
  for (const context of [0, 256, 1024, 4096, 8192]) {
    const ratio = tokenSplit(high, INPUTS, context).rate / tokenSplit(low, INPUTS, context).rate;
    near(ratio, D.ratioModel, 0.001, `ratio at ${context}`);
    near(ratio, 1.5, 0.001, `ratio at ${context}`);
  }
});

test("a longer context slows every row and only the memory part grows", () => {
  for (const r of D.rows) {
    const a = tokenSplit(r, INPUTS, 0);
    const b = tokenSplit(r, INPUTS, 4096);
    assert.ok(b.rate < a.rate);
    assert.ok(b.memoryMs > a.memoryMs);
    assert.equal(b.gpuMs, a.gpuMs);
  }
  assert.throws(() => tokenSplit(D.rows[0], INPUTS, -1));
  assert.throws(() => tokenSplit(D.rows[0], INPUTS, Number.NaN));
});

test("segments run end to end and a part with no time is not drawn", () => {
  const scale = pxPerMs(D.rows, INPUTS, 8192, 300);
  for (const r of D.rows) {
    const s = tokenSplit(r, INPUTS, 0);
    const segs = barSegments(s, 96, scale);
    assert.deepEqual(segs.map((g) => g.part), ["memory", "gpu"]);
    assert.equal(segs[0].x, 96);
    near(segs[1].x, segs[0].x + segs[0].width, 1e-9, "abutting");
    near(segs[1].x + segs[1].width, 96 + s.totalMs * scale, 1e-9, "bar end");
  }
  const withCpu = barSegments({ ...tokenSplit(D.rows[0], INPUTS, 0), cpuMs: 1 }, 0, 1);
  assert.deepEqual(withCpu.map((g) => g.part), ["memory", "gpu", "cpu"]);
});

test("the slowest row at the longest context fills the track and no more", () => {
  const scale = pxPerMs(D.rows, INPUTS, 8192, 300);
  const widths = D.rows.map((r) => tokenSplit(r, INPUTS, 8192).totalMs * scale);
  near(Math.max(...widths), 300, 1e-9, "track");
  for (const context of [0, 1024, 8192]) {
    for (const r of D.rows) assert.ok(tokenSplit(r, INPUTS, context).totalMs * scale <= 300 + 1e-9);
  }
});

test("the bars are in the ratio of the clocks", () => {
  const [low, high] = D.rows.map((r) => tokenSplit(r, INPUTS, 0));
  near(low.memoryMs / high.memoryMs, 3199 / 2133, 1e-9, "memory");
  near(low.gpuMs / high.gpuMs, 918 / 612, 1e-9, "gpu");
});

test("shares and premiums print as whole percents", () => {
  assert.equal(percent(D.splits[0].memoryShare), "73%");
  assert.equal(percent(D.splits[0].gpuShare), "27%");
  assert.equal(percent(D.energyPremiumModel), "10%");
  assert.equal(percent(D.energyPremiumLine), "17%");
  assert.equal(percent(D.residualLimit), "1%");
});
