// DCI-216: the arithmetic behind the R960's traffic overlay. Run with
// `npm test` (node --test). The trace is saved from the engine and kept
// current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { flipShare, gauge, onlineSockets, pairLinks, ringArcs } from "../src/accessGlyphs.ts";
import type { Arithmetic, PlacementState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/placement.json", import.meta.url), "utf8"),
) as { trace: PlacementState[]; arithmetic: Arithmetic };
const { trace, arithmetic } = FX;

const at = (step: number) => {
  const s = trace[step];
  return {
    ring: ringArcs(s.localPer10k),
    links: pairLinks(onlineSockets(s.activeRegions), s.linkUtilPermille),
    gauge: gauge(s.bandwidthPerSocketGbs, arithmetic.peakGbsPerSocket, s.linkCeilingGbs, s.bandwidthLimiter),
  };
};

test("step 5: a quarter local, every link full, the bar stops on the link tick", () => {
  const g = at(5);
  assert.deepEqual([g.ring.localPercent, g.ring.remotePercent], [25, 75]);
  assert.equal(g.links.length, 6);
  assert.ok(g.links.every((l) => l.fill === 1 && !l.dark));
  assert.equal(g.gauge.ringed, "links");
  assert.equal(g.gauge.linkTick.offScale, false);
  assert.equal(g.gauge.bar, g.gauge.linkTick.at);
});

test("step 7: nine in ten local, links 23.5%, the bar stops on the channel tick", () => {
  const g = at(7);
  assert.deepEqual([g.ring.localPercent, g.ring.remotePercent], [90, 10]);
  assert.ok(g.links.every((l) => l.fill === 0.235));
  assert.equal(g.gauge.ringed, "channels");
  assert.equal(g.gauge.bar, g.gauge.channelTick.at);
  assert.deepEqual([g.gauge.linkTick.offScale, g.gauge.linkTick.gbs], [true, 1200]);
});

test("step 8: the three links to socket 4 are dark, the others 35.2%", () => {
  const g = at(8);
  const dark = g.links.filter((l) => l.dark);
  assert.deepEqual(dark.map((l) => [l.a, l.b]), [[1, 4], [2, 4], [3, 4]]);
  assert.ok(g.links.filter((l) => !l.dark).every((l) => l.fill === 0.352));
  assert.deepEqual([g.gauge.linkTick.offScale, g.gauge.linkTick.gbs], [true, 800]);
});

test("step 9 is step 7 again", () => {
  assert.deepEqual(at(9), at(7));
});

test("the ceilings meet at 42.6% remote on four sockets", () => {
  const f = flipShare(arithmetic.peakGbsPerSocket, arithmetic.linkCapacityGbs, 4);
  assert.equal(Math.round(f * 1000) / 1000, 0.426);
  assert.ok(trace[5].remotePer10k / 10000 > f);
  assert.ok(trace[7].remotePer10k / 10000 < f);
});
