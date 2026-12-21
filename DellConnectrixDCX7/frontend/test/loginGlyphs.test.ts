// DCI-321 and DCI-324: the ladder, the directory card and the chart scale.
// Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  directoryLines,
  drainWords,
  ladder,
  logShare,
  rungWords,
  shortName,
} from "../src/loginGlyphs.ts";

test("a host lights one more rung per login step", () => {
  assert.deepEqual(ladder(0, "host").lit, [false, false, false, false]);
  assert.deepEqual(ladder(1, "host").lit, [true, false, false, false]);
  assert.deepEqual(ladder(2, "host").lit, [true, true, false, false]);
  assert.deepEqual(ladder(3, "host").lit, [true, true, true, false]);
  assert.deepEqual(ladder(4, "host").lit, [true, true, true, true]);
  assert.equal(ladder(0, "host").label, "not logged in");
  assert.equal(ladder(3, "host").label, "rung 3 of 4, zoned");
  assert.equal(ladder(4, "host").label, "rung 4 of 4, session");
  assert.equal(ladder(9, "host").label, "rung 4 of 4, session");
});

test("a target's top rung counts the hosts logged in to it", () => {
  assert.deepEqual(ladder(3, "storage", 0).lit, [true, true, true, false]);
  assert.equal(ladder(3, "storage", 0).count, 0);
  assert.deepEqual(ladder(3, "storage", 2).lit, [true, true, true, true]);
  assert.equal(ladder(3, "storage", 2).count, 2);
  assert.equal(ladder(3, "storage", 2).label, "rung 3 of 3, zoned, 2 hosts logged in");
  assert.equal(ladder(3, "storage", 1).label, "rung 3 of 3, zoned, 1 host logged in");
  assert.equal(ladder(2, "storage").count, null);
  // A target never reports a fourth rung of its own.
  assert.equal(ladder(4, "storage", 1).label, "rung 3 of 3, zoned, 1 host logged in");
});

test("the probe step strikes the target the host was never told about", () => {
  assert.deepEqual(directoryLines(["stor-s2"], []), [{ target: "stor-s2", struck: false }]);
  assert.deepEqual(directoryLines(["stor-s2"], ["stor-s1"]), [
    { target: "stor-s2", struck: false },
    { target: "stor-s1", struck: true },
  ]);
  assert.deepEqual(directoryLines([], []), []);
  // Something in the directory is never struck.
  assert.deepEqual(directoryLines(["stor-s2"], ["stor-s2"]), [{ target: "stor-s2", struck: false }]);
});

test("words for a screen reader", () => {
  assert.equal(shortName("stor-s2"), "s2");
  const h3 = {
    device: "host-h3", kind: "host" as const, rung: 4, fcid: "01 02 00",
    sees: ["stor-s2"], refused: ["stor-s1"], sessions: 1,
  };
  assert.equal(
    rungWords(h3),
    "rung 4 of 4, session, address 01 02 00, name server lists s2, s1 refused, not in its directory",
  );
  const off = { ...h3, rung: 0, fcid: null, sees: [], refused: [], sessions: 0 };
  assert.equal(rungWords(off), "not logged in");
});

test("the log scale keeps 4 and 766 on one chart", () => {
  assert.equal(logShare(73536, 73536), 1);
  assert.equal(logShare(0, 73536), 0);
  const small = logShare(640, 73536);
  assert.ok(small > 0.6 && small < 0.7, String(small));
  assert.ok(logShare(4, 766) > 0.35);
  assert.ok(logShare(1, 766) > 0.2);
});

test("drain times in words", () => {
  assert.equal(drainWords(73.9), "about 74 s");
  assert.equal(drainWords(1.0), "about 1 s");
  assert.equal(drainWords(0.2), "under 1 s");
});
