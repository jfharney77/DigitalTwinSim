// DCI-261. traces.json is kept equal to the engine by
// backend/tests/test_actor_lanes.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { ACTOR, axis, laneChips, laneTotals, steadySpan } from "../src/actorLanes.ts";
import type { TimedStep } from "../src/actorLanes.ts";

const TRACES: Record<string, TimedStep[]> = JSON.parse(
  readFileSync(new URL("./traces.json", import.meta.url), "utf8"),
);
const happy = TRACES["zero-touch"];
const fails = TRACES["attestation-fails"];
const voucher = TRACES["voucher-missing"];

test("happy path: 120 s of person, 180 s of device, 420 s of Orchestrator", () => {
  assert.deepEqual(laneTotals(laneChips(happy)), {
    site: 120, device: 180, orchestrator: 420, office: 0,
  });
});

test("happy path: the person's lane holds one chip, then stays empty", () => {
  const site = laneChips(happy).filter((c) => c.lane === "site");
  assert.deepEqual(site.map((c) => [c.start, c.end]), [[0, 120]]);
  assert.equal(happy.at(-1)!.elapsedSeconds, 780);
});

test("happy path: chips tile 0 to 720 s, then the steady line runs to 780", () => {
  let at = 0;
  for (const c of laneChips(happy)) {
    assert.equal(c.start, at);
    at = c.end;
  }
  assert.equal(at, 720);
  assert.deepEqual(steadySpan(happy), { start: 720, end: 780, step: 7 });
  assert.equal(axis(happy).length, 1);
});

test("attestation fails: one break at 780 s and a second person chip", () => {
  const [first, second, ...rest] = axis(fails);
  assert.equal(rest.length, 0);
  assert.equal(first.end, 780);
  assert.equal(second.start, 3 * 86_400);
  const site = laneChips(fails).filter((c) => c.lane === "site");
  assert.deepEqual(site.map((c) => [c.phase, c.instant]), [
    ["power", false], ["replace", true],
  ]);
});

test("a wait is never counted as anyone's work", () => {
  assert.deepEqual(laneTotals(laneChips(fails)), {
    site: 120, device: 210, orchestrator: 390 + 780, office: 0,
  });
});

test("voucher missing: one visit to the site and one act at head office", () => {
  const chips = laneChips(voucher);
  assert.equal(chips.filter((c) => c.lane === "site").length, 1);
  assert.deepEqual(
    chips.filter((c) => c.lane === "office").map((c) => c.phase),
    ["registered"],
  );
  // The late device's set-up is folded into "managed", so it is a chip here.
  assert.equal(chips.at(-1)!.phase, "managed");
  assert.equal(steadySpan(voucher), null);
});

test("every phase served has an entry", () => {
  for (const s of Object.values(TRACES).flat()) assert.ok(s.phase in ACTOR, s.phase);
});
