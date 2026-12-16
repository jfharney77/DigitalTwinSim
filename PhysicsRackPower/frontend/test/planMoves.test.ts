// DCI-069: what the planner panel sends and how it names the answer, checked
// without a DOM. The plans are saved from the backend's planner and kept
// current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  describeMove,
  describeShed,
  rungEvents,
  rungTitle,
  samePlan,
  scenarioFromNow,
  scriptedMovesAhead,
  shedEvents,
  withoutEvents,
} from "../src/planMoves.ts";
import type { PlanResponse, Scenario } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/ups-and-plan.json", import.meta.url), "utf8"),
) as { plans: Record<string, { scenario: Scenario; plan: PlanResponse }> };

const lopsided = FX.plans["plan-the-moves"];
const surge = FX.plans["breaker-math"];

test("at t = 0 the request is the scenario itself", () => {
  assert.deepEqual(scenarioFromNow(lopsided.scenario, 0), lopsided.scenario);
  assert.deepEqual(scenarioFromNow(surge.scenario, 0), surge.scenario);
});

test("the lopsided ladder is 0 to 4 moves, 8.87 A down to 0.44 A", () => {
  const rungs = lopsided.plan.rungs;
  assert.deepEqual(rungs.map((r) => r.moves.length), [0, 1, 2, 3, 4]);
  assert.deepEqual(rungs.map((r) => r.neutralAmps), [8.87, 6.4, 3.55, 1.93, 0.44]);
  assert.deepEqual(rungs.map(rungTitle), ["As it stands", "1 move", "2 moves", "3 moves", "4 moves"]);
});

test("moves are named by the slot's label", () => {
  const rung = lopsided.plan.rungs[2];
  assert.deepEqual(
    rung.moves.map((m) => describeMove(m, lopsided.scenario.config)),
    ["move DB 1 from A to B", "move DB 2 from A to C"],
  );
});

test("applying a rung queues one move-load per move at the cursor's second", () => {
  const rung = lopsided.plan.rungs[2];
  assert.deepEqual(rungEvents(rung, 42), [
    { atS: 42, action: "move-load", index: 2, phase: "B" },
    { atS: 42, action: "move-load", index: 3, phase: "C" },
  ]);
  assert.deepEqual(rungEvents(lopsided.plan.rungs[0], 42), []);
});

test("after applied moves the request plans from the new layout", () => {
  const rung = lopsided.plan.rungs[2];
  const applied: Scenario = {
    ...lopsided.scenario,
    events: [...lopsided.scenario.events, ...rungEvents(rung, 42)],
  };
  // Before the moves fire they are still ahead.
  assert.deepEqual(
    scenarioFromNow(applied, 41).config.loads.map((l) => l.phase).slice(0, 6),
    ["A", "A", "A", "A", "A", "A"],
  );
  const now = scenarioFromNow(applied, 42);
  assert.deepEqual(
    now.config.loads.map((l) => l.phase).slice(0, 6),
    ["A", "A", "B", "C", "A", "A"],
  );
  assert.deepEqual(now.events, []);
  // The caller's scenario is not edited.
  assert.equal(applied.config.loads[2].phase, "A");
});

test("load changes still to come stay in the request; past ones become the watts", () => {
  const before = scenarioFromNow(surge.scenario, 60);
  assert.equal(before.events.length, 4);
  assert.deepEqual(before.config.loads.slice(0, 4).map((l) => l.powerW), [800, 800, 800, 800]);
  const after = scenarioFromNow(surge.scenario, 120);
  assert.equal(after.events.length, 0);
  assert.deepEqual(after.config.loads.slice(0, 4).map((l) => l.powerW), [1200, 1200, 1200, 1200]);
  assert.deepEqual(withoutEvents(before).events, []);
});

test("the surge plan is made for the peak: two moves, not one", () => {
  assert.equal(surge.plan.usesPeak, true);
  assert.deepEqual(surge.plan.planningWatts.slice(0, 4), [1200, 1200, 1200, 1200]);
  assert.deepEqual(surge.plan.rungs.map((r) => [r.moves.length, r.feasible]), [[0, false], [2, true]]);
});

test("scripted moves ahead are counted, and equal plans compare equal", () => {
  const sc: Scenario = {
    ...lopsided.scenario,
    events: [
      { atS: 120, action: "move-load", index: 1, phase: "B" },
      { atS: 150, action: "move-load", index: 4, phase: "B" },
      { atS: 60, action: "utility-fail" },
    ],
  };
  assert.equal(scriptedMovesAhead(sc, 0), 2);
  assert.equal(scriptedMovesAhead(sc, 120), 1);
  assert.equal(scriptedMovesAhead(sc, 150), 0);
  assert.ok(samePlan(lopsided.plan.rungs, JSON.parse(JSON.stringify(lopsided.plan.rungs))));
  assert.ok(!samePlan(lopsided.plan.rungs, surge.plan.rungs));
});

test("the ladder in one sentence", async () => {
  const { ladderSummary } = await import("../src/planMoves.ts");
  assert.equal(
    ladderSummary(lopsided.plan.rungs),
    "4 moves cut the neutral from 8.87 A to 0.44 A; more moves buy nothing.",
  );
  assert.equal(
    ladderSummary(surge.plan.rungs),
    "2 moves clear the 80% line; 2 moves cut the neutral from 21.30 A to 5.32 A; more moves buy nothing.",
  );
  assert.equal(
    ladderSummary([lopsided.plan.rungs[4]]),
    "Nothing to move: no layout of these servers puts less than 0.44 A in the neutral.",
  );
  assert.equal(
    ladderSummary([{ moves: [], neutralAmps: 30, worstPhasePct: 120, feasible: false }]),
    "No set of moves holds every phase under the 80% line.",
  );
});

// TI-046: the two-PDU planner's answer as events and as a sentence.
test("a shed plan re-plugs, then takes servers off", () => {
  const shed = { removed: [2], moves: [[1, "A", "B"]] as [number, "A", "B"][], worstFailoverPct: 62.5 };
  const { config } = lopsided.scenario;
  assert.deepEqual(shedEvents(shed, 7), [
    { atS: 7, action: "move-load", index: 1, phase: "B" },
    { atS: 7, action: "set-load", index: 2, value: 0 },
  ]);
  assert.equal(
    describeShed(shed, config),
    `Take ${config.loads[2].label} off the rack, move ${config.loads[1].label} from A to B.`,
  );
  assert.equal(
    describeShed({ removed: [], moves: [], worstFailoverPct: 40 }, config),
    "No server has to leave the rack.",
  );
});
