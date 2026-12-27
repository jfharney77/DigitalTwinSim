// DCI-392: the faceplate helpers behind FabricView. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  cages,
  describeUplinks,
  ratioBadge,
  ratioText,
  roleAt,
  sfpOnPairLink,
} from "../src/uplinks.ts";
import type { UplinkRole } from "../src/types.ts";

test("ratios read the way the trace labels them", () => {
  assert.equal(ratioText(1.5), "1.5:1");
  assert.equal(ratioText(3), "3:1");
  assert.equal(ratioText(1.375), "1.375:1");
  assert.equal(ratioText(0), "no ratio");
});

test("the badge is the sum, or says the switch is not forwarding", () => {
  assert.equal(ratioBadge(true, 600, 200, 3), "600 down / 200 up · 3:1");
  assert.equal(ratioBadge(false, 0, 0, 0), "not forwarding");
});

test("24 SFP28 and 4 QSFP28 cages fit inside the block without overlap", () => {
  for (const right of [true, false]) {
    const cs = cages(11, 20, 34, 15, right);
    assert.equal(cs.filter((c) => c.kind === "sfp").length, 24);
    assert.equal(cs.filter((c) => c.kind === "qsfp").length, 4);
    for (const c of cs) {
      assert.ok(c.x >= 11 && c.x + c.w <= 45, `x ${c.x}`);
      assert.ok(c.y >= 20 && c.y + c.h <= 35, `y ${c.y}`);
    }
    for (let i = 0; i < cs.length; i++)
      for (let j = i + 1; j < cs.length; j++) {
        const a = cs[i], b = cs[j];
        const apart =
          a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
        assert.ok(apart, `${i} overlaps ${j}`);
      }
  }
});

test("pair-link ports face the other switch", () => {
  const roles: UplinkRole[] = ["spine", "spine", "vlti", "vlti"];
  // Left switch: QSFP28 group on its right, pair link rightmost.
  assert.deepEqual([0, 1, 2, 3].map((i) => roleAt(roles, i, true)), roles);
  // Right switch: mirrored, pair link leftmost.
  assert.deepEqual([0, 1, 2, 3].map((i) => roleAt(roles, i, false)),
    ["vlti", "vlti", "spine", "spine"]);
});

test("the 25 GbE build marks ports 23 and 24, and only in that build", () => {
  assert.deepEqual([21, 22, 23].map((i) => sfpOnPairLink(i, "25g", 2)), [false, true, true]);
  assert.equal(sfpOnPairLink(23, "100g", 2), false);
  assert.equal(sfpOnPairLink(23, "none", 0), false);
});

test("the screen-reader sentence names every port and the sum", () => {
  const s = describeUplinks("Switch A", ["spine", "spine", "idle", "idle"], "600 down / 200 up · 3:1");
  assert.equal(
    s,
    "Switch A 100 GbE ports: port 1 to a spine, port 2 to a spine, port 3 pair link, no peer, " +
      "port 4 pair link, no peer. 600 down / 200 up · 3:1.",
  );
});
