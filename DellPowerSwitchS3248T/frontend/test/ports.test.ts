// DCI-262: the helpers behind the row map and the ports card. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  describeFaceplate,
  endpointLook,
  endpointsPerRack,
  faceplate,
  portBadge,
  rackLayout,
  rowPlan,
} from "../src/ports.ts";
import type { PortState } from "../src/types.ts";

const DEFAULT = { servers: 8, secondBmc: false, fabricSwitches: 2, pdus: 2, controllers: 1 };

test("the illustrative rack is 13 ports and three racks fit", () => {
  assert.equal(endpointsPerRack(DEFAULT), 13);
  assert.deepEqual(rowPlan(DEFAULT), { perRack: 13, racks: 3, used: 39, spare: 9, copperGbps: 39 });
});

test("a second management port per server is 21 ports and two racks", () => {
  const two = { ...DEFAULT, secondBmc: true };
  assert.equal(endpointsPerRack(two), 21);
  assert.deepEqual(rowPlan(two), { perRack: 21, racks: 2, used: 42, spare: 6, copperGbps: 42 });
});

test("the spare is always less than one more rack, and copper never reaches the uplinks", () => {
  for (let servers = 1; servers <= 40; servers += 1) {
    for (const secondBmc of [false, true]) {
      const plan = rowPlan({ ...DEFAULT, servers, secondBmc });
      assert.equal(plan.used + plan.spare, 48);
      if (plan.racks > 0) assert.ok(plan.spare < plan.perRack);
      assert.ok(plan.copperGbps < 200);
    }
  }
  assert.equal(rowPlan({ ...DEFAULT, servers: 60 }).racks, 0);
  assert.equal(rowPlan({ servers: 0, secondBmc: false, fabricSwitches: 0, pdus: 0, controllers: 0 }).racks, 0);
});

test("the badge reads the way the counters do", () => {
  assert.equal(portBadge(false, 0, 0, 48), "not powered");
  assert.equal(portBadge(true, 39, 0, 9), "39 of 48 ports in use · 9 free");
  assert.equal(portBadge(true, 38, 1, 9), "38 of 48 ports in use · 1 failed · 9 free");
});

test("48 RJ45, 4 SFP+ and 2 QSFP28 cages fit inside the block without overlap", () => {
  const [x, y, w, h] = [13, 19, 74, 15];
  const cs = faceplate(x, y, w, h);
  assert.equal(cs.filter((c) => c.kind === "rj45").length, 48);
  assert.equal(cs.filter((c) => c.kind === "sfp").length, 4);
  assert.equal(cs.filter((c) => c.kind === "qsfp").length, 2);
  for (const c of cs) {
    assert.ok(c.x >= x && c.x + c.w <= x + w, `${c.kind}${c.index} x`);
    assert.ok(c.y >= y + h / 2 - 1e-9 && c.y + c.h <= y + h, `${c.kind}${c.index} y`);
  }
  for (let i = 0; i < cs.length; i += 1) {
    for (let j = i + 1; j < cs.length; j += 1) {
      const a = cs[i];
      const b = cs[j];
      const apart =
        a.x + a.w <= b.x + 1e-9 || b.x + b.w <= a.x + 1e-9 ||
        a.y + a.h <= b.y + 1e-9 || b.y + b.h <= a.y + 1e-9;
      assert.ok(apart, `${a.kind}${a.index} overlaps ${b.kind}${b.index}`);
    }
  }
  // Odd-numbered ports (even index) on the top row, as on a real faceplate.
  assert.ok(cs[0].y < cs[1].y && cs[0].x === cs[1].x);
});

test("a rack's endpoint squares stay inside it, one per endpoint, ids as the trace names them", () => {
  const rows = [
    { id: "idrac", label: "iDRAC", count: 8 },
    { id: "bmc2", label: "second port", count: 8 },
    { id: "leaf", label: "fabric switch", count: 2 },
    { id: "pdu", label: "PDU", count: 2 },
    { id: "ctrl", label: "controller", count: 1 },
  ];
  const lay = rackLayout("rack-3", rows, 68, 40, 30, 27);
  assert.equal(lay.squares.length, 21);
  assert.equal(lay.labels.length, 5);
  assert.ok(lay.squares.some((s) => s.id === "rack-3:pdu:0"));
  for (const s of lay.squares) {
    assert.ok(s.x >= 68 && s.x + s.size <= 98, s.id);
    assert.ok(s.y >= 40 && s.y + s.size <= 67, s.id);
  }
  assert.equal(lay.labels[0].text, "8 iDRAC");
});

test("an endpoint's look follows the step", () => {
  assert.equal(endpointLook(2, 2, 0, false, false), "elsewhere");
  assert.equal(endpointLook(0, 3, 0, false, false), "dark");
  assert.equal(endpointLook(0, 3, 13, false, false), "linked");
  assert.equal(endpointLook(0, 3, 13, true, false), "reachable");
  assert.equal(endpointLook(2, 3, 12, true, true), "down");
});

test("the faceplate reads out for a screen reader", () => {
  const off: PortState[] = Array(48).fill("off");
  assert.equal(describeFaceplate(off), "The switch is not powered; all 48 copper ports are dark.");
  const s: PortState[] = [...Array(38).fill("linked"), "failed", ...Array(9).fill("free")];
  assert.equal(describeFaceplate(s), "48 copper ports: 38 linked, 9 free, 1 failed.");
});
