// DCI-286: bar scales, the platform's share and the beaten-by rule, on the
// three-engines scenario's own last-second rows (pinned in
// backend/tests/test_charge_adapter_t1.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  barGeometry, barScales, beatenBy, beatenTitle, beats, platformShare,
} from "../src/legGlyphs.ts";
import type { LegRow } from "../src/legGlyphs.ts";

const CPU: LegRow = { engine: "cpu", tokS: 6.0, tokJEngine: 0.1091, tokJSystem: 0.0674, systemW: 89.0, dba: 21.8 };
const GPU: LegRow = { engine: "gpu", tokS: 39.2, tokJEngine: 0.3913, tokJSystem: 0.2963, systemW: 132.3, dba: 33.3 };
const NPU: LegRow = { engine: "npu", tokS: 30.0, tokJEngine: 0.75, tokJSystem: 0.3812, systemW: 78.7, dba: 21.8 };
const ROWS = [CPU, GPU, NPU];

test("one scale per column: the largest tok/s and the largest engine tok/J", () => {
  assert.deepEqual(barScales(ROWS), { tokS: 39.2, tokJ: 0.75 });
  assert.deepEqual(barScales([]), { tokS: 0, tokJ: 0 });
});

test("the platform takes about half of the NPU's tokens per joule and under a quarter of the GPU's", () => {
  assert.equal(platformShare(GPU).toFixed(2), "0.24");
  assert.equal(platformShare(NPU).toFixed(2), "0.49");
  assert.equal(platformShare(CPU).toFixed(2), "0.38");
  assert.equal(platformShare({ ...CPU, tokJEngine: 0 }), 0);
  assert.equal(platformShare({ ...CPU, tokJSystem: 9 }), 0);
});

test("the CPU row is beaten by the NPU; GPU and NPU are the real choice", () => {
  assert.deepEqual(beatenBy(ROWS), { cpu: "npu", gpu: null, npu: null });
  assert.equal(beats(NPU, CPU), true);
  assert.equal(beats(GPU, CPU), false);   // faster and more efficient, but more watts and louder
  assert.equal(beats(GPU, NPU), false);
  assert.equal(beats(NPU, GPU), false);
});

test("a row never beats its equal, and half a decibel does not decide a tag", () => {
  assert.equal(beats(CPU, { ...CPU }), false);
  const louder = { ...NPU, engine: "npu2", dba: 22.2 };
  assert.equal(beats(louder, CPU), true);           // 0.4 dB(A) louder: inside the tolerance
  assert.equal(beats({ ...louder, dba: 22.4 }, CPU), false);
  // Several beat it: the fastest is named.
  const fast = { ...NPU, engine: "fast", tokS: 35 };
  assert.equal(beatenBy([CPU, NPU, fast]).cpu, "fast");
});

test("the tooltip names the four comparisons", () => {
  const t = beatenTitle(CPU, NPU);
  for (const part of ["NPU against CPU", "30.0 against 6.0 tok/s", "0.38 against 0.07 tok/J system",
    "79 against 89 W", "21.8 against 21.8 dB(A)"]) {
    assert.ok(t.includes(part), `${part} in ${t}`);
  }
});

test("bar lengths: the solid part never passes the outline", () => {
  const s = barScales(ROWS);
  const g = barGeometry(NPU, s, 120);
  assert.equal(g.engine, 120);
  assert.equal(Math.round(g.system), 61);
  assert.equal(Math.round(g.speed), 92);
  assert.equal(Math.round(barGeometry(GPU, s, 120).speed), 120);
  const odd = barGeometry({ ...CPU, tokJSystem: 5 }, s, 120);
  assert.equal(odd.system, odd.engine);
  assert.deepEqual(barGeometry(CPU, { tokS: 0, tokJ: 0 }, 120), { speed: 0, engine: 0, system: 0 });
});
