import assert from "node:assert/strict";
import { test } from "node:test";

import { ghostFor, stripeCells, stripeName, stripeShape } from "../src/stripeGlyphs.ts";

const node = (x: number) => ({ x, y: 18.5, w: 13, h: 10 });
const nodes = [node(56), node(70.5), node(85)];
const f910 = {
  id: "pool-f910",
  model: "F910",
  compatibilityClass: "F900/F910",
  nodeIds: ["a", "b", "c"],
  provisioned: true,
  drivesPerNode: 24,
  driveTb: 15.36,
  rawTb: 1105.92,
  usableTb: 737.28,
  usedTb: 90,
  usedPercent: 12.2,
  stripeDataUnits: 4,
  stripeParityUnits: 2,
  nextNodeUsableTb: 368.64,
};
const regions = new Map([
  ["pool-f910", { x: 56, y: 13.5, w: 42, h: 4 }],
  ["a", nodes[0]],
]);

test("each node contributes exactly two cells", () => {
  const cells = stripeCells(nodes, f910);
  assert.equal(cells.length, 6);
  for (const n of nodes) {
    assert.equal(cells.filter((c) => c.x >= n.x && c.x + c.w <= n.x + n.w + 1e-9).length, 2);
  }
  assert.equal(cells.filter((c) => c.parity).length, 2);
});

test("no stripe for an unprovisioned pool", () => {
  assert.deepEqual(stripeCells([node(56)], { stripeDataUnits: 0, stripeParityUnits: 0 }), []);
});

test("the ghost shows on pool and tiered only", () => {
  for (const phase of ["pool", "tiered"]) {
    assert.deepEqual(ghostFor([f910], phase, regions)?.lines, ["+1 node:", "+369 TB usable"]);
  }
  for (const phase of ["running", "rack", "join", "policy", "move", "stranded"]) {
    assert.equal(ghostFor([f910], phase, regions), null);
  }
});

test("no ghost and no usable figure for a stranded node", () => {
  const stranded = { ...f910, provisioned: false, nextNodeUsableTb: null };
  assert.equal(ghostFor([stranded], "pool", regions), null);
});

test("names", () => {
  assert.equal(stripeShape(f910), "4+2");
  assert.match(stripeName(f910), /4 data units and 2 parity units/);
});
