// The layer peel (makeRegionLook) is pure; the camera tween and the
// reduced-motion hook need a renderer and are in dom/motion.test.tsx.
import { test } from "node:test";
import assert from "node:assert/strict";
import { makeRegionLook } from "../src/components/tour/motion.ts";

const BOUNDS = { width: 100, height: 60 };
// Centre of the map is (50, 30).
const REGIONS = [
  { id: "lid", x: 0, y: 0, w: 100, h: 60 }, // centred exactly on the map
  { id: "left", x: 0, y: 25, w: 10, h: 10 }, // centre (5, 30): due left
  { id: "below", x: 45, y: 50, w: 10, h: 10 }, // centre (50, 55): due below
  { id: "corner", x: 80, y: 0, w: 20, h: 20 }, // centre (90, 10): right and up
  { id: "core", x: 40, y: 20, w: 20, h: 20 },
];
const LAYERS = { lid: 0, left: 0, below: 1, corner: 0, core: 2, phantom: 0 };
const NONE = new Set<string>();
const SOLID = { opacity: 1, dx: 0, dy: 0 };
const close = (a: number, b: number) => Math.abs(a - b) < 1e-9;

test("nothing is peeled when the step reveals layer 0", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 0, NONE, BOUNDS, false);
  for (const r of REGIONS) assert.deepEqual(look(r.id), SOLID);
});

test("a region on a layer at or below the reveal depth stays solid; shallower ones ghost", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 1, NONE, BOUNDS, false);
  assert.deepEqual(look("below"), SOLID); // layer 1 == reveal 1
  assert.deepEqual(look("core"), SOLID); // layer 2 > reveal 1
  assert.ok(look("left").opacity < 0.5);
  assert.ok(look("corner").opacity < 0.5);
});

test("a peeled region slides straight away from the map centre", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 1, NONE, BOUNDS, false);
  const left = look("left");
  assert.ok(left.dx < 0);
  assert.ok(close(left.dy, 0));
  const corner = look("corner");
  assert.ok(corner.dx > 0 && corner.dy < 0);
  // Direction is the unit vector from the centre to the region's centre.
  assert.ok(close(corner.dx / corner.dy, (90 - 50) / (10 - 30)));
  // One layer peeled: every peeled region moves the same distance.
  assert.ok(close(Math.hypot(left.dx, left.dy), Math.hypot(corner.dx, corner.dy)));
});

test("the slide grows by the same amount for each further layer peeled", () => {
  const dist = (reveal: number, id: string) => {
    const l = makeRegionLook(REGIONS, LAYERS, reveal, NONE, BOUNDS, false)(id);
    return Math.hypot(l.dx, l.dy);
  };
  const one = dist(1, "left");
  assert.ok(one > 0);
  assert.ok(close(dist(2, "left"), 2 * one));
  assert.ok(close(dist(3, "left"), 3 * one));
  // A layer-1 region under reveal 2 has been passed by one layer, not two.
  assert.ok(close(dist(2, "below"), one));
  const below = makeRegionLook(REGIONS, LAYERS, 2, NONE, BOUNDS, false)("below");
  assert.ok(close(below.dx, 0) && below.dy > 0);
});

test("a lit region is never ghosted, whatever its layer", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 3, new Set(["left", "core"]), BOUNDS, false);
  assert.deepEqual(look("left"), SOLID);
  assert.deepEqual(look("core"), SOLID);
  assert.ok(look("corner").opacity < 1);
});

test("under reduced motion a peeled region ghosts in place", () => {
  const moving = makeRegionLook(REGIONS, LAYERS, 2, NONE, BOUNDS, false);
  const still = makeRegionLook(REGIONS, LAYERS, 2, NONE, BOUNDS, true);
  for (const r of REGIONS) {
    const look = still(r.id);
    assert.equal(look.dx, 0);
    assert.equal(look.dy, 0);
    assert.equal(look.opacity, moving(r.id).opacity);
  }
});

test("a region centred on the map ghosts without moving and without NaN", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 2, NONE, BOUNDS, false)("lid");
  assert.ok(look.opacity < 1);
  assert.equal(look.dx, 0);
  assert.equal(look.dy, 0);
});

test("ids the map does not know are handled: no layer means layer 0, no geometry means no slide", () => {
  const look = makeRegionLook(REGIONS, LAYERS, 1, NONE, BOUNDS, false);
  // In the layer map but not among the regions.
  assert.deepEqual(look("phantom"), { opacity: look("left").opacity, dx: 0, dy: 0 });
  // In neither: treated as layer 0, so it is peeled at reveal 1...
  assert.ok(look("nowhere").opacity < 1);
  // ...and solid at reveal 0.
  assert.deepEqual(makeRegionLook(REGIONS, LAYERS, 0, NONE, BOUNDS, false)("nowhere"), SOLID);
});
