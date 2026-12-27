// DCI-161: the FabricView glyph helpers, checked without a DOM. The fixture is
// kept equal to the engine by backend/tests/test_engine.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  bondsPerDrawn,
  capacityBar,
  linkMarks,
  memberPips,
  restoreClock,
  versionBadges,
} from "../src/fabricGlyphs.ts";
import type { Arithmetic, FabricState } from "../src/types.ts";

const fixture = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as { arithmetic: Arithmetic; trace: FabricState[] };
const { trace, arithmetic } = fixture;
const steps = trace.map((_, i) => i);

test("filled pips equal bondMembersUp on every step", () => {
  for (const s of trace) {
    const pips = memberPips(s);
    const on = [pips.leafA, pips.leafB].filter((p) => p === "on").length;
    assert.equal(on, s.bondMembersUp);
  }
  assert.deepEqual(trace.slice(4).map((s) => s.bondMembersUp), [2, 2, 2, 1, 1, 1, 1, 2, 2]);
});

test("the delay-restore clock shows on steps 9 and 10 only, full then empty", () => {
  const clocks = steps.map((i) => restoreClock(trace, i, arithmetic.delayRestoreSeconds));
  assert.deepEqual(steps.filter((i) => clocks[i]), [9, 10]);
  assert.deepEqual(clocks[9], { leaf: "leaf-b", fraction: 1, secondsLeft: 90 });
  assert.deepEqual(clocks[10], { leaf: "leaf-b", fraction: 0, secondsLeft: 0 });
});

test("version badges differ exactly when two versions run in the domain", () => {
  for (const i of steps) {
    const badges = versionBadges(trace, i);
    assert.equal(badges["leaf-a"] !== badges["leaf-b"], trace[i].versionsInDomain === 2);
  }
  assert.deepEqual(versionBadges(trace, 8), { "leaf-a": "v1", "leaf-b": "v1" });
  assert.deepEqual(versionBadges(trace, 9), { "leaf-a": "v1", "leaf-b": "v2" });
});

test("capacity halves on steps 7 to 10 and never empties once the ports are up", () => {
  const fractions = trace.slice(4).map((s) => capacityBar(s, arithmetic).fraction);
  assert.deepEqual(fractions, [1, 1, 1, 0.5, 0.5, 0.5, 0.5, 1, 1]);
  assert.equal(capacityBar(trace[7], arithmetic).label, "4,800 of 9,600 Gb/s to servers");
});

test("each of the four drawn bonds stands for twelve", () => {
  assert.equal(bondsPerDrawn(arithmetic.servers, 4), 12);
});

test("the upgrade trace carries no failure marks", () => {
  for (const s of trace) {
    assert.deepEqual(linkMarks(s), { vltiDown: false, heartbeatDown: false, shut: [], dualPrimary: [] });
  }
});

test("a held-down secondary is marked shut and runs no delay-restore clock", () => {
  const held: FabricState = {
    ...trace[9],
    vltiUp: false,
    heartbeatUp: true,
    leavesClaimingPrimary: 1,
  };
  assert.deepEqual(linkMarks(held).shut, ["leaf-b"]);
  assert.equal(restoreClock([held], 0, arithmetic.delayRestoreSeconds), null);
});

test("a split brain tags both leaves", () => {
  const split = { ...trace[5], vltiUp: false, heartbeatUp: false, leavesClaimingPrimary: 2 };
  assert.deepEqual(linkMarks(split), {
    vltiDown: true,
    heartbeatDown: true,
    shut: [],
    dualPrimary: ["leaf-a", "leaf-b"],
  });
});
