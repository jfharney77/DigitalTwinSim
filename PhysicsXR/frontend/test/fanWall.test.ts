import assert from "node:assert/strict";
import { test } from "node:test";
import { fanActions, fanStates, speedLine, wallAdvice, zoneLine } from "../src/fanWall.ts";
import type { SimEvent } from "../src/types.ts";

const story: SimEvent[] = [
  { atS: 120, action: "kill-fan", index: 0 },
  { atS: 600, action: "pull-fan", index: 0 },
  { atS: 900, action: "fit-blank", index: 0 },
];

test("fan states follow the events the way the engine applies them", () => {
  assert.deepEqual(fanStates(story, 0, 4), ["live", "live", "live", "live"]);
  assert.equal(fanStates(story, 120, 4)[0], "stopped");
  assert.equal(fanStates(story, 120, 4, "flap")[0], "flap");
  assert.equal(fanStates(story, 700, 4)[0], "empty");
  assert.equal(fanStates(story, 1200, 4)[0], "blank");
  const renewed = [...story, { atS: 1000, action: "restore-fan", index: 0 } as SimEvent];
  assert.equal(fanStates(renewed, 1200, 4)[0], "live");
});

test("a fan that is turning cannot be pulled or blanked", () => {
  const events: SimEvent[] = [
    { atS: 10, action: "pull-fan", index: 1 },
    { atS: 20, action: "fit-blank", index: 2 },
    { atS: 30, action: "kill-fan", index: 9 },
  ];
  assert.deepEqual(fanStates(events, 100, 4), ["live", "live", "live", "live"]);
});

test("the actions on offer match the state", () => {
  assert.deepEqual(fanActions("live", 0).map((a) => a.action), ["kill-fan"]);
  assert.deepEqual(fanActions("stopped", 0).map((a) => a.action), ["pull-fan", "fit-blank", "restore-fan"]);
  assert.deepEqual(fanActions("empty", 2).map((a) => a.action), ["fit-blank", "restore-fan"]);
  assert.deepEqual(fanActions("blank", 2).map((a) => a.action), ["restore-fan"]);
  assert.equal(fanActions("empty", 2)[0].label, "Fit a blank over 3");
});

test("the duct line names the lanes and never prints a minus sign", () => {
  assert.equal(zoneLine({ "lane-a": 16.9, "lane-b": 25 }), "processor lane 16.9 CFM · card lane 25.0 CFM");
  assert.equal(zoneLine({ "socket-1": -2.25, "socket-2": 30 }), "CPU 1 side 2.3 CFM backwards · CPU 2 side 30.0 CFM");
});

test("the advice is about the open slot first", () => {
  assert.equal(wallAdvice(["live", "live"], 0), null);
  assert.match(wallAdvice(["stopped", "live"], 58.9) ?? "", /59% less air/);
  assert.match(wallAdvice(["empty", "stopped"], 70) ?? "", /Leave a dead fan in, or fit a blank/);
  assert.match(wallAdvice(["blank", "live"], 42) ?? "", /nothing runs backwards/);
});

test("zone-first speeds read per duct, rounded to whole percent", () => {
  assert.equal(speedLine({ "lane-a": 100, "lane-b": 62.3 }), "processor lane 100% · card lane 62%");
  assert.equal(speedLine({ "socket-1": 91.4, "socket-2": 64 }), "CPU 1 side 91% · CPU 2 side 64%");
});
