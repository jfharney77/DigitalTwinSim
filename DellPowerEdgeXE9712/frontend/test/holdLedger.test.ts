// DCI-374: the hold panel's picking and bar arithmetic. Run with `npm test`
// (node --test). The fixture is GET /api/hold as served, kept current by
// backend/tests/test_hold.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  bars,
  breakevenMinutes,
  jobSizes,
  pickRow,
  restartTimes,
  scaleMax,
  verdictText,
} from "../src/holdLedger.ts";
import type { HoldResponse } from "../src/holdLedger.ts";

const data = JSON.parse(
  readFileSync(new URL("./fixtures/hold.json", import.meta.url), "utf8"),
) as HoldResponse;

test("the default answer is the 15-minute row of the grid", () => {
  assert.deepEqual(pickRow(data.grid, data.jobGpus, data.restartMinutes), data.result);
  assert.equal(data.result!.survivorsGpuHours, 30.3);
  assert.equal(data.result!.savingGpuHours, 80.3);
  assert.equal(data.holdGpuHours, 110.6);
  assert.deepEqual(jobSizes(data.grid), [64, 68]);
  assert.equal(restartTimes(data.grid).length, 25);
  assert.equal(pickRow(data.grid, 64, 7), null);
});

test("the break-even is the backend's, (g / G) x T", () => {
  assert.equal(Number(breakevenMinutes(data, 64).toFixed(1)), data.breakevenRestartMinutes);
  assert.equal(breakevenMinutes(data, 64).toFixed(1), "81.9");
  assert.equal(breakevenMinutes(data, 68).toFixed(1), "87.0");
});

test("the verdict changes side at the break-even, for every row", () => {
  for (const r of data.grid) {
    const even = breakevenMinutes(data, r.jobGpus);
    assert.equal(r.verdict, r.restartMinutes < even ? "run-survivors" : "hold", `${r.jobGpus}/${r.restartMinutes}`);
  }
});

test("one scale, and the survivors' bar passes the hold bar past break-even", () => {
  const max = scaleMax(data);
  assert.equal(max, Math.max(...data.grid.map((r) => r.survivorsGpuHours)));
  const at = (m: number) => bars(data, pickRow(data.grid, 64, m));
  assert.ok(at(15).waiting + at(15).moving < at(15).hold);
  assert.ok(at(80).waiting + at(80).moving < at(80).hold);
  assert.ok(at(85).waiting + at(85).moving > at(85).hold);
  assert.ok(at(120).waiting + at(120).moving <= 1 + 1e-9);
  assert.equal(at(15).hold, data.holdGpuHours / max);
  assert.deepEqual(bars(data, null), { hold: data.holdGpuHours / max, waiting: 0, moving: 0 });
});

test("the sentence names the choice and the numbers", () => {
  assert.equal(
    verdictText(data, data.result, false),
    "Run the survivors: 30.3 GPU-hours idle against 110.6 held, 80.3 saved. The two are equal when moving back takes 81.9 minutes.",
  );
  assert.match(verdictText(data, pickRow(data.grid, 64, 90), false), /^Hold: running the survivors would idle 120\.3 GPU-hours against 110\.6 held, 9\.7 more\./);
  assert.equal(
    verdictText(data, data.result, true),
    "Hold. The job needs all 72 GPUs, so 110.6 GPU-hours idle either way.",
  );
});
