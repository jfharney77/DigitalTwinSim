// DCI-371: where the seam stitches go. Run with `npm test` (node --test). The
// trace, seams and both maps are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  GAP,
  PAD,
  anchors,
  clip,
  crossedSeams,
  freeStretches,
  stitchLabel,
  stitchSummary,
  stitches,
} from "../src/seamStitches.ts";
import type { Box, SeamLike } from "../src/seamStitches.ts";

const { trace, seams, regions, otherRegions } = JSON.parse(
  readFileSync(new URL("./fixtures/seams.json", import.meta.url), "utf8"),
) as {
  trace: { step: number; phase: string; cfHandoffs: number }[];
  seams: SeamLike[];
  regions: Box[];
  otherRegions: Box[];
};
const PHASES = trace.map((s) => s.phase);
const at = (step: number, mode: "platform" | "separate") =>
  stitches(mode === "platform" ? regions : otherRegions, seams, PHASES, step, trace[step].cfHandoffs, mode);

test("the stitches accumulate exactly as cfHandoffs counts", () => {
  const counts = trace.map((_, i) => at(i, "platform").length);
  assert.deepEqual(counts, [0, 0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 6]);
  assert.deepEqual(counts, trace.map((s) => s.cfHandoffs));
  assert.deepEqual(trace.map((_, i) => at(i, "separate").length), counts);
  assert.equal(at(1, "platform").length, 0);
  assert.equal(at(2, "platform").length, 1);
  assert.equal(at(7, "platform").length, 3);
  assert.equal(at(11, "separate").length, 6);
});

test("closed on the platform's map, open on the two-product map", () => {
  assert.ok(at(11, "platform").every((s) => s.closed));
  assert.ok(at(11, "separate").every((s) => !s.closed));
  // Same geometry in both panes: the two maps keep every region in place.
  assert.deepEqual(
    at(11, "platform").map((s) => [s.a, s.b, s.mid]),
    at(11, "separate").map((s) => [s.a, s.b, s.mid]),
  );
  const first = at(2, "platform")[0];
  assert.equal(first.id, "identity-twice");
  assert.equal(first.text, seams[0].here);
  assert.equal(at(2, "separate")[0].text, seams[0].separately);
});

test("a count that disagrees with cfHandoffs is refused", () => {
  assert.throws(() => stitches(regions, seams, PHASES, 7, 2, "platform"), /disagree/);
  assert.throws(() => stitches(regions, seams, PHASES, 0, 1, "separate"), /disagree/);
  const lost = seams.map((s, i) => (i === 0 ? { ...s, regions: ["access", "nowhere"] } : s));
  assert.throws(() => stitches(regions, lost, PHASES, 2, 1, "platform"), /does not have/);
});

test("every stitch ends on its two regions' edges", () => {
  const onEdge = (p: { x: number; y: number }, b: Box) =>
    ((p.x === b.x || p.x === b.x + b.w) && p.y === b.y + b.h / 2) ||
    ((p.y === b.y || p.y === b.y + b.h) && p.x === b.x + b.w / 2);
  for (const s of at(11, "platform")) {
    const seam = seams.find((x) => x.id === s.id)!;
    const [a, b] = seam.regions.map((id) => regions.find((r) => r.id === id)!);
    assert.ok(onEdge(s.a, a), `${s.id} starts on ${a.id}`);
    assert.ok(onEdge(s.b, b), `${s.id} ends on ${b.id}`);
  }
});

test("no knot or hand-off mark sits on a region", () => {
  for (const s of at(11, "separate")) {
    for (const r of regions) {
      const inside =
        s.mid.x > r.x - PAD && s.mid.x < r.x + r.w + PAD && s.mid.y > r.y - PAD && s.mid.y < r.y + r.h + PAD;
      assert.ok(!inside, `${s.id}'s mark is on ${r.id}`);
    }
  }
  // And no two marks are close enough to touch.
  const marks = at(11, "separate").map((s) => s.mid);
  for (let i = 0; i < marks.length; i++) {
    for (let j = i + 1; j < marks.length; j++) {
      assert.ok(Math.hypot(marks[i].x - marks[j].x, marks[i].y - marks[j].y) > 3, `${i} and ${j}`);
    }
  }
});

test("an open stitch stops short of its mark on both sides", () => {
  for (const s of at(11, "separate")) {
    const [[, end], [start]] = s.halves;
    const d0 = Math.hypot(s.mid.x - end.x, s.mid.y - end.y);
    const d1 = Math.hypot(start.x - s.mid.x, start.y - s.mid.y);
    assert.ok(Math.abs(d0 - GAP) < 1e-9 && Math.abs(d1 - GAP) < 1e-9, s.id);
  }
});

test("clipping and free stretches on a line through one box", () => {
  const box: Box = { id: "b", x: 4, y: -1, w: 2, h: 2 };
  const p = { x: 0, y: 0 };
  const q = { x: 10, y: 0 };
  const c = clip(p, q, box)!;
  assert.ok(Math.abs(c[0] - 0.37) < 1e-9 && Math.abs(c[1] - 0.63) < 1e-9);
  assert.equal(clip(p, q, { ...box, y: 5 }), null);
  const free = freeStretches(p, q, [box]);
  assert.equal(free.length, 2);
  assert.ok(Math.abs(free[0][1] - 0.37) < 1e-9 && Math.abs(free[1][0] - 0.63) < 1e-9);
  // Anchors are the nearest pair of edge midpoints: here, the facing edges.
  const a: Box = { id: "a", x: 0, y: 0, w: 2, h: 2 };
  const b: Box = { id: "c", x: 8, y: 0, w: 2, h: 2 };
  assert.deepEqual(anchors(a, b), [{ x: 2, y: 1 }, { x: 8, y: 1 }]);
});

test("what a stitch and the map say", () => {
  const closed = at(2, "platform");
  assert.match(stitchLabel(closed[0]), /^Seam closed here: Identity configured twice\. Single sign-on/);
  assert.match(stitchLabel(closed[0]), /this twin's reading, not Dell's count/);
  assert.match(stitchLabel(at(2, "separate")[0]), /^Seam crossed by hand: Identity configured twice\. Directory/);
  assert.equal(stitchSummary([]), "");
  assert.match(stitchSummary(at(7, "separate")), /^ 3 of 6 seams drawn, each a hand-off between two consoles: /);
  assert.equal(crossedSeams(seams, PHASES, 11).length, 6);
});
