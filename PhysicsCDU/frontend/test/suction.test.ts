import assert from "node:assert/strict";
import { test } from "node:test";

import { kpaPerMetre, ladder, suctionSentence, suctionStatus } from "../src/suction.ts";

// Readings from the lost-charge-at-altitude scenario's own trace
// (backend/tests/test_npsh.py pins the same numbers).
const charged = {
  suctionKpaAbs: 250.68, vapourKpa: 13.51, npshaM: 23.91, npshrM: 2.0,
  npshRatio: 11.955, cavitating: false, highPointKpaAbs: 240.81,
  highPointBelowRoom: false, roomKpaAbs: 83.52, tankKpaG: 182.15, pumpsAlive: 3,
};
const loaded = {
  suctionKpaAbs: 38.52, vapourKpa: 13.51, npshaM: 2.52, npshrM: 2.17,
  npshRatio: 1.163, cavitating: false, highPointKpaAbs: 58.66,
  highPointBelowRoom: true, roomKpaAbs: 83.52, tankKpaG: 0, pumpsAlive: 3,
};
const failed = {
  suctionKpaAbs: 45.91, vapourKpa: 14.23, npshaM: 3.2, npshrM: 3.47,
  npshRatio: 0.92, cavitating: true, highPointKpaAbs: 58.67,
  highPointBelowRoom: true, roomKpaAbs: 83.52, tankKpaG: 0, pumpsAlive: 2,
};

test("status follows the ratio and the two lines", () => {
  assert.equal(suctionStatus(charged), "ok");
  assert.equal(suctionStatus(loaded), "warning");
  assert.equal(suctionStatus(failed), "cavitating");
  assert.equal(suctionStatus({ ...charged, pumpsAlive: 0, npshRatio: undefined }), "stopped");
});

test("rho g is recovered from the reading", () => {
  assert.ok(Math.abs(kpaPerMetre(charged) - 9.92) < 0.05);
  assert.equal(kpaPerMetre({ pumpsAlive: 3 }), 9.9);
});

test("the ladder keeps its order and its scale", () => {
  const a = ladder(charged);
  assert.equal(a.max, 300);
  assert.ok(a.vapour < a.need && a.need < a.suction);
  assert.ok(a.room < a.top);
  const b = ladder(failed);
  assert.equal(b.max, 150);
  // Cavitating: what the pumps need is above what they have.
  assert.ok(b.need > b.suction);
  assert.ok(b.top < b.room);
  for (const v of [b.vapour, b.need, b.suction, b.room, b.top]) {
    assert.ok(v >= 0 && v <= 1);
  }
});

test("the sentence names the state and the top of the rack", () => {
  assert.match(suctionSentence(failed, false), /ratio 0\.92\. Below 1: the pumps are cavitating\./);
  assert.match(suctionSentence(failed, false), /25 kPa below the room/);
  assert.match(suctionSentence(loaded, true), /under the 1\.3/);
  assert.doesNotMatch(suctionSentence(charged, false), /below the room/);
  assert.match(suctionSentence({ ...charged, pumpsAlive: 0, npshRatio: undefined }, false), /No pump is running/);
});
