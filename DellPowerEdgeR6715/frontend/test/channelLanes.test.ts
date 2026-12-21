// DCI-366: the arithmetic behind ServerView's channel lanes and the sweep
// bar. Run with `npm test` (node --test). The fixture is saved from the
// engine and kept current by backend/tests/test_lanes.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  SWEEP_AXIS_SECONDS,
  channelLanes,
  fastestMts,
  laneGbps,
  laneSummary,
  seconds2,
  sweep,
  sweepSeconds,
  sweepText,
} from "../src/channelLanes.ts";
import type { Box, ChannelSlots, LaneStep } from "../src/channelLanes.ts";

interface Step extends LaneStep {
  step: number;
  phase: string;
  dimmsInstalled: number;
  dimmGb: number;
  laneGbps: number[];
  sweepSeconds: number | null;
}
const { trace, channels, processorRegionId, regions } = JSON.parse(
  readFileSync(new URL("./fixtures/lanes.json", import.meta.url), "utf8"),
) as { trace: Step[]; channels: ChannelSlots[]; processorRegionId: string; regions: Box[] };
const REF = fastestMts(trace);
const lanesAt = (i: number) => channelLanes(channels, regions, processorRegionId, trace[i], REF);
const near = (a: number, b: number) => Math.abs(a - b) < 1e-9;

test("twelve lanes, A to L, on every step, each the engine's figure", () => {
  assert.equal(REF, 5200);
  for (const s of trace) {
    const lanes = channelLanes(channels, regions, processorRegionId, s, REF);
    assert.deepEqual(lanes.map((l) => l.channel).join(""), "ABCDEFGHIJKL");
    lanes.forEach((l, i) => {
      assert.ok(near(l.gbps, s.laneGbps[i]), `step ${s.step} channel ${l.channel}`);
      assert.equal(l.gbps, s.channelDimms[i] > 0 ? (s.busMts * 8) / 1000 : 0);
      assert.equal(l.empty, s.channelDimms[i] === 0);
      assert.equal(l.doubled, s.channelDimms[i] === 2);
    });
    assert.ok(near(lanes.reduce((a, l) => a + l.gbps, 0), s.bandwidthGbps), `step ${s.step}`);
  }
});

test("twelve DIMMs: twelve lanes of 41.6 GB/s at full width", () => {
  const lanes = lanesAt(7);
  assert.deepEqual(lanes.map((l) => l.gbps), Array(12).fill(41.6));
  assert.ok(lanes.every((l) => l.share === 1 && !l.slowed && !l.doubled));
});

test("the thirteenth DIMM: twelve lanes of 32.0 GB/s and one ring", () => {
  const lanes = lanesAt(8);
  assert.deepEqual(lanes.map((l) => l.gbps), Array(12).fill(32));
  assert.deepEqual(lanes.filter((l) => l.doubled).map((l) => l.channel), ["A"]);
  assert.ok(lanes.every((l) => l.slowed));
  assert.ok(lanes.every((l) => near(l.share, 4000 / 5200)));
});

test("sixteen DIMMs: eight lanes of 32.0 GB/s and four empty", () => {
  const lanes = lanesAt(9);
  assert.equal(lanes.filter((l) => l.gbps === 32).length, 8);
  assert.deepEqual(lanes.filter((l) => l.empty).map((l) => l.channel), ["D", "F", "J", "L"]);
  assert.ok(lanes.filter((l) => l.empty).every((l) => l.gbps === 0 && l.share === 0 && !l.slowed));
  assert.equal(lanes.filter((l) => l.doubled).length, 8);
});

test("an empty board has twelve empty lanes", () => {
  assert.ok(lanesAt(0).every((l) => l.empty && l.gbps === 0));
  assert.equal(laneGbps(0, 5200), 0);
  assert.equal(laneGbps(1, 5200), 41.6);
  assert.equal(laneGbps(2, 4000), 32);
});

test("each lane runs level from the processor's edge to the middle of its slot pair", () => {
  const byId = new Map(regions.map((r) => [r.id, r]));
  const cpu = byId.get(processorRegionId)!;
  const lanes = lanesAt(7);
  for (const l of lanes) {
    const [a, b] = l.slotIds.map((id) => byId.get(id)!);
    assert.ok(near(l.x2, (a.x + a.w / 2 + b.x + b.w / 2) / 2));
    assert.ok(l.x2 > a.x && l.x2 < b.x + b.w);
    assert.equal(l.y1, l.y2);
    assert.ok(l.y1 > cpu.y && l.y1 < cpu.y + cpu.h);
    assert.equal(l.x1, l.x2 < cpu.x ? cpu.x : cpu.x + cpu.w);
    // Clear of the slot labels, which sit at the slots' middle.
    assert.ok(Math.abs(l.y1 - (a.y + a.h / 2)) >= 3);
  }
  // Six a side, and no two on a side share a height.
  for (const left of [true, false]) {
    const ys = lanes.filter((l) => (l.x2 < cpu.x) === left).map((l) => l.y1);
    assert.equal(ys.length, 6);
    assert.equal(new Set(ys).size, 6);
  }
});

test("sweep times: 1.54 s at twelve DIMMs, 4.00 s at sixteen, twenty and twenty-four", () => {
  const got = Object.fromEntries(trace.map((s) => [s.step, sweepSeconds(s)]));
  assert.equal(got[0], null);
  for (const s of trace) {
    if (s.sweepSeconds === null) assert.equal(got[s.step], null);
    else assert.ok(near(got[s.step]!, s.sweepSeconds));
  }
  assert.deepEqual(
    [7, 8, 9, 10, 11, 12].map((i) => seconds2(got[i]!)),
    ["1.54", "2.17", "4.00", "4.00", "4.00", "3.08"],
  );
  for (const i of [1, 2, 3, 4, 5, 6]) assert.equal(seconds2(got[i]!), "1.54");
});

test("the sweep bar sits on a fixed five-second axis with the twelve-DIMM build as its tick", () => {
  assert.equal(SWEEP_AXIS_SECONDS, 5);
  const s = sweep(trace[11], trace);
  assert.ok(near(s.share, 4 / 5));
  assert.equal(seconds2(s.referenceSeconds!), "1.54");
  assert.ok(near(s.referenceShare, 768 / 499.2 / 5));
  assert.deepEqual(sweep(trace[0], trace).share, 0);
  assert.equal(sweep(trace[0], trace).seconds, null);
  assert.equal(sweep({ ...trace[11], capacityGb: 6144 }, trace).share, 1);
});

test("the caption says what is drawn", () => {
  assert.deepEqual(laneSummary(lanesAt(0), trace[0]), [
    "No memory installed: 12 empty channels, and nothing to carry.",
  ]);
  assert.deepEqual(laneSummary(lanesAt(7), trace[7]), [
    "12 lanes at 41.6 GB/s each, 499.2 GB/s in all, on a bus running at 5,200 MT/s.",
    "No channel holds two DIMMs.",
  ]);
  assert.deepEqual(laneSummary(lanesAt(8), trace[8]), [
    "12 lanes at 32.0 GB/s each, 384.0 GB/s in all, on a bus running at 4,000 MT/s.",
    "Channel A holds two DIMMs, and that one channel sets the speed of all 12.",
  ]);
  assert.deepEqual(laneSummary(lanesAt(9), trace[9]), [
    "8 lanes at 32.0 GB/s each, 256.0 GB/s in all, on a bus running at 4,000 MT/s.",
    "4 channels are empty and carry nothing.",
    "Every populated channel holds two DIMMs; one would be enough to set this speed.",
  ]);
  assert.equal(laneSummary(lanesAt(1), trace[1])[0], "1 lane at 41.6 GB/s, on a bus running at 5,200 MT/s.");
  assert.equal(sweepText(sweep(trace[8], trace)), "2.17 s to read all memory once at the ceiling.");
  assert.equal(sweepText(sweep(trace[0], trace)), "No memory installed, so there is nothing to read.");
});
