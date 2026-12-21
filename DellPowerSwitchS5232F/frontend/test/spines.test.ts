// DCI-232: the helpers behind the row map and the fabric card. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  SPINE_PORTS,
  describeSpines,
  design,
  fmtMs,
  incastMs,
  landing,
  linkPoints,
  ratioText,
  spineBadge,
  spineCages,
} from "../src/spines.ts";

test("two spines hold 16 leaves and four hold 32, both at 3:1", () => {
  const two = design(2)!;
  const four = design(4)!;
  assert.deepEqual([two.links, two.leaves, two.serverPorts, two.ratio], [2, 16, 768, 3]);
  assert.deepEqual([four.links, four.leaves, four.serverPorts, four.ratio], [1, 32, 1536, 3]);
});

test("one spine away costs half on two spines and a quarter on four", () => {
  const two = design(2)!;
  const four = design(4)!;
  assert.deepEqual([two.upGbpsOneDown, two.ratioOneDown, two.shareLostPct], [200, 6, 50]);
  assert.deepEqual([four.upGbpsOneDown, four.ratioOneDown, four.shareLostPct], [300, 4, 25]);
  const one = design(1)!;
  assert.deepEqual([one.leaves, one.upGbpsOneDown, one.ratioOneDown, one.shareLostPct], [8, 0, 0, 100]);
});

test("every design uses all 32 ports, and an uneven spread is refused", () => {
  for (const n of [1, 2, 4]) {
    const d = design(n)!;
    assert.equal(d.leaves * d.links, SPINE_PORTS);
  }
  assert.equal(design(3), null);
  assert.equal(design(0), null);
});

test("ratio text", () => {
  assert.equal(ratioText(3), "3:1");
  assert.equal(ratioText(1.5), "1.5:1");
  assert.equal(ratioText(0), "cut off");
});

test("incast: four senders fill half of 32 MB in 0.43 ms and all of it in 0.85 ms", () => {
  assert.equal(incastMs(32, 0.5, 4).toFixed(3), "0.427");
  assert.equal(incastMs(32, 1, 4).toFixed(3), "0.853");
  assert.equal(incastMs(32, 0.5, 2).toFixed(2), "1.28");
  assert.equal(incastMs(32, 0.5, 1), Infinity);
  assert.equal(fmtMs(incastMs(32, 0.5, 4)), "0.43 ms");
  assert.equal(fmtMs(Infinity), "never");
});

test("spine badges", () => {
  assert.equal(spineBadge("up", 32), "32 of 32 ports used");
  assert.equal(spineBadge("up", 16), "16 of 32 ports used");
  assert.equal(spineBadge("absent", 0), "not fitted");
  assert.equal(spineBadge("dark", 0), "not powered");
  assert.equal(spineBadge("reloading", 32), "reloading");
  assert.equal(spineBadge("failed", 32), "failed");
  assert.equal(
    describeSpines(["up", "reloading", "absent", "absent"], 32),
    "Spine A: 32 of 32 ports used. Spine B: reloading. Spine C: not fitted. Spine D: not fitted",
  );
});

test("32 cages sit inside the spine box in two rows and do not overlap", () => {
  const box = { x: 5.5, y: 6.5, w: 20.5, h: 14 };
  const cages = spineCages(box.x, box.y, box.w, box.h);
  assert.equal(cages.length, 32);
  assert.equal(new Set(cages.map((c) => c.y)).size, 2);
  for (const c of cages) {
    assert.ok(c.x >= box.x && c.x + c.w <= box.x + box.w);
    assert.ok(c.y >= box.y && c.y + c.h <= box.y + box.h);
  }
  for (let i = 1; i < 16; i += 1) assert.ok(cages[i].x >= cages[i - 1].x + cages[i - 1].w);
  assert.ok(cages[16].y >= cages[0].y + cages[0].h);
});

test("links land in order along the spine and lower rows route through the gap", () => {
  const spine = { x: 3, y: 4, w: 20.5, h: 14 };
  const a = landing(spine, 0, 16);
  const b = landing(spine, 15, 16);
  assert.ok(a.x > spine.x && b.x < spine.x + spine.w && a.x < b.x);
  assert.equal(a.y, 18);
  const top = { x: 3, y: 31, w: 10.7, h: 8.5 };
  const low = { x: 3, y: 42.5, w: 10.7, h: 8.5 };
  assert.equal(linkPoints(top, spine, 0, 16, 31, 0, 2).split(" ").length, 2);
  const pts = linkPoints(low, spine, 8, 16, 31, 0, 2).split(" ");
  assert.equal(pts.length, 5);
  // the vertical run is left of the box above it
  const gapX = Number(pts[2].split(",")[0]);
  assert.ok(gapX < top.x);
});
