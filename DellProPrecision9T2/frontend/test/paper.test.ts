// The watt bars' arithmetic (DCI-377). Run with `npm test` (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { AXIS_MAX_W, restRoom, scale, verdict, wattBar } from "../src/paper.ts";

const W = 640;
const TWO_600 = { cpu: 250, gpu: 1200, rest: 140 };
const TWO_300 = { cpu: 250, gpu: 600, rest: 140 };
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} vs ${b}`);

test("the segments lie end to end and sum to the total", () => {
  for (const parts of [TWO_600, TWO_300, { cpu: 150, gpu: 50, rest: 140 }]) {
    const bar = wattBar(parts, 1500, W);
    assert.equal(bar.total, parts.cpu + parts.gpu + parts.rest);
    assert.deepEqual(bar.segments.map((s) => s.key), ["cpu", "gpu", "rest"]);
    for (let i = 1; i < bar.segments.length; i++) {
      near(bar.segments[i].x, bar.segments[i - 1].x + bar.segments[i - 1].width);
    }
    const last = bar.segments[2];
    near(last.x + last.width, bar.peakX);
  }
});

test("widths are proportional to watts", () => {
  const bar = wattBar(TWO_600, 1500, W);
  const perWatt = (W - 8) / AXIS_MAX_W;
  for (const s of bar.segments) near(s.width, s.watts * perWatt);
});

test("two 600 W cards pass the 1,500 W line by 90 W", () => {
  const bar = wattBar(TWO_600, 1500, W);
  assert.equal(bar.total, 1590);
  assert.equal(bar.spare, null);
  assert.equal(bar.over?.watts, 90);
  near(bar.over!.x, bar.limitX);
  near(bar.over!.x + bar.over!.width, bar.peakX);
  assert.ok(bar.peakX <= W - 4, "the bar stays on the axis");
  assert.equal(verdict(1590, 1500), "90 W over");
});

test("two 300 W cards leave 510 W spare", () => {
  const bar = wattBar(TWO_300, 1500, W);
  assert.equal(bar.total, 990);
  assert.equal(bar.over, null);
  assert.equal(bar.spare?.watts, 510);
  near(bar.spare!.x, bar.peakX);
  near(bar.spare!.x + bar.spare!.width, bar.limitX);
  assert.equal(verdict(990, 1500), "510 W spare");
});

test("a sum on the rating has no margin either way", () => {
  const bar = wattBar({ cpu: 250, gpu: 110, rest: 140 }, 500, W);
  assert.equal(bar.over, null);
  assert.equal(bar.spare, null);
  assert.equal(verdict(500, 500), "no margin");
});

test("the result without the estimate", () => {
  assert.equal(restRoom(TWO_600, 1500), 50);
  assert.equal(restRoom(TWO_300, 1500), 650);
  assert.equal(restRoom({ cpu: 150, gpu: 600, rest: 140 }, 750), 0);
});

test("the scale maps zero and the axis end to the padded edges", () => {
  const x = scale(W);
  near(x(0), 4);
  near(x(AXIS_MAX_W), W - 4);
  assert.equal(verdict(1234567, 0), "1,234,567 W over");
});
