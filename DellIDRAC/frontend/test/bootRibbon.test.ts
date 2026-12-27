// DCI-361: the boot ribbon's arithmetic against the engine's own trace. The
// fixture is kept equal to the engine by
// backend/tests/test_boot_ribbon_fixture.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  dominantKind,
  hasRibbon,
  joulesAt,
  layout,
  marks,
  segments,
  summary,
  xAt,
} from "../src/bootRibbon.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/traces.json", import.meta.url), "utf8"),
);
const ORDER = ["memory", "network", "sideband", "io", "power", "security", "sensor", "soc"];

test("one segment per step that takes time, as wide as its seconds", () => {
  const segs = segments(fx.bringUp, fx.kinds, ORDER);
  assert.equal(segs.length, 13);
  assert.deepEqual(segs.map((s) => s.width), [1, 2, 3, 4, 8, 6, 6, 25, 7, 6, 6, 6, 6]);
  assert.deepEqual(segs.map((s) => s.height), [4, 5, 5, 6, 7, 7, 8, 8, 7, 7, 7, 6, 6]);
  assert.deepEqual(segs.map((s) => s.joules), [4, 10, 15, 24, 56, 42, 48, 200, 49, 42, 42, 36, 36]);
  const last = segs[segs.length - 1];
  assert.equal(last.x0 + last.width, fx.bringUp[fx.bringUp.length - 1].elapsedSeconds);
  assert.equal(last.x0 + last.width, 86);
  segs.forEach((s, i) => i && assert.equal(s.x0, segs[i - 1].x0 + segs[i - 1].width));
});

test("Lifecycle Controller init is the widest segment, 25 s", () => {
  const segs = segments(fx.bringUp);
  const widest = segs.reduce((a, s) => (s.width > a.width ? s : a));
  assert.match(widest.label, /Lifecycle Controller/);
  assert.equal(widest.width, 25);
  assert.equal(segs.filter((s) => s.width === 25).length, 1);
});

test("marks: reachable at 62 s, console live at 80 s, 568 J at ready", () => {
  const ms = marks(fx.bringUp);
  assert.deepEqual(ms.map((m) => [m.id, m.step, m.seconds]), [
    ["reachable", 9, 62],
    ["console", 12, 80],
  ]);
  assert.equal(joulesAt(fx.bringUp, 12), 568);
  assert.equal(joulesAt(fx.bringUp, 0), 0);
  assert.equal(joulesAt(fx.bringUp, 13), 604);
});

test("summary figures", () => {
  const s = summary(fx.bringUp);
  assert.equal(s.readySeconds, 80);
  assert.equal(s.readyJoules, 568);
  assert.equal(s.readyMeanWatts, 7.1);
  assert.equal(s.longestShareOfReady, 31.3); // 25 of 80 s is 31.25%
  assert.equal(s.reachableSeconds, 62);
  assert.equal(s.reachableShareOfReady, 77.5);
  assert.equal(s.totalSeconds, 86);
  assert.equal(s.totalJoules, 604);
  assert.equal(s.outageSeconds, null);
});

test("the firmware update gets its own marks: the outage", () => {
  assert.ok(hasRibbon(fx.rollback));
  const ms = marks(fx.rollback);
  assert.deepEqual(ms.map((m) => [m.id, m.seconds]), [
    ["dark", 210],
    ["back", 330],
  ]);
  const s = summary(fx.rollback);
  assert.equal(s.outageSeconds, 120);
  assert.equal(s.readySeconds, null);
  assert.equal(s.totalSeconds, 340);
  const segs = segments(fx.rollback);
  assert.equal(segs.reduce((a, x) => a + x.width, 0), 340);
});

test("no ribbon for traces told in days, or with a clock that runs back", () => {
  assert.ok(hasRibbon(fx.bringUp));
  assert.equal(hasRibbon(fx.predictive), false);
  assert.equal(hasRibbon([]), false);
  const back = fx.bringUp.map((s: object) => ({ ...s }));
  back[5].elapsedSeconds = 2;
  assert.equal(hasRibbon(back), false);
});

test("kind: the most frequent, ties by the given order", () => {
  assert.equal(dominantKind(["soc", "flash", "dram"], fx.kinds, ORDER), "memory");
  assert.equal(dominantKind(["soc", "nic", "sb-ncsi"], fx.kinds, ORDER), "network");
  assert.equal(dominantKind(["soc", "nic", "sb-ncsi"], fx.kinds, ["soc", ...ORDER]), "soc");
  assert.equal(dominantKind([], fx.kinds, ORDER), null);
  const kinds = segments(fx.bringUp, fx.kinds, ORDER).map((s) => s.kind);
  assert.equal(kinds[0], "power");
  assert.equal(kinds[7], "memory"); // Lifecycle Controller: flash and DRAM
  assert.equal(kinds[8], "network"); // the NIC step
});

test("layout keeps the total, the order and a minimum drawn width", () => {
  const segs = segments(fx.bringUp);
  const exact = layout(segs, 86);
  assert.deepEqual(exact.map((b) => b.w), segs.map((s) => s.width));
  const boxes = layout(segs, 100, 2.5);
  const end = boxes[boxes.length - 1];
  assert.ok(Math.abs(end.x + end.w - 100) < 1e-9);
  assert.ok(boxes.every((b) => b.w >= 2.5 - 1e-9));
  assert.equal(boxes[0].w, 2.5); // the 1 s step is drawn wider than true
  boxes.forEach((b, i) => i && assert.ok(Math.abs(b.x - (boxes[i - 1].x + boxes[i - 1].w)) < 1e-9));
  const widest = boxes.reduce((a, b) => (b.w > a.w ? b : a));
  assert.equal(boxes.indexOf(widest), 7);
  // A mark sits on the boundary of the step that ends there.
  assert.ok(Math.abs(xAt(62, segs, boxes) - (boxes[8].x + boxes[8].w)) < 1e-9);
  assert.equal(xAt(0, segs, boxes), 0);
  assert.ok(Math.abs(xAt(86, segs, boxes) - 100) < 1e-9);
  assert.ok(Math.abs(xAt(999, segs, boxes) - 100) < 1e-9);
});
