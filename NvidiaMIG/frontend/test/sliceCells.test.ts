// DCI-131: the arithmetic behind GpuView's slice cells, idle hatching, queue
// bar and time-slicing outline. Run with `npm test` (node --test). The states
// are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  UNITS_PER_SLICE,
  cellsFor,
  ghostBar,
  idleUnits,
  lostRects,
  queueBar,
  sizeOf,
  unfilledRects,
  unitWidth,
  wallMarks,
  wallSentence,
} from "../src/sliceCells.ts";
import type { LaneMarks, SmLane } from "../src/sliceCells.ts";

interface Step {
  phase: string;
  instancePhases: string[];
  demandUnits: number[];
  deliveredUnits: number[];
  cfDeliveredUnits: number[];
  idleCapacityStrandedPercent: number;
  clockFactor?: number;
  lostUnits?: number[];
}

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/states.json", import.meta.url), "utf8"),
) as {
  unitsPerSlice: number;
  gpuUnits: number;
  sizes: number[];
  smBlocks: (SmLane & { id: string })[];
  bandRight: number[];
  default: Step[];
  uncontained: Step[];
  power: Step[];
};

const SM = FX.smBlocks;
const step = (phase: string, trace: Step[] = FX.default) => {
  const s = trace.find((x) => x.phase === phase);
  assert.ok(s, `no ${phase} step in the fixture`);
  return s;
};
const marksOf = (s: Step): LaneMarks[] =>
  wallMarks(SM, FX.bandRight, {
    phases: s.instancePhases,
    demand: s.demandUnits,
    delivered: s.deliveredUnits,
    cfDelivered: s.cfDeliveredUnits,
    clockFactor: s.clockFactor,
    lost: s.lostUnits,
  });
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
/** Width in map units back to units of work, on lane i's scale. */
const units = (i: number, w: number) => w / unitWidth(SM[i]);

test("the helper's scale is the engine's", () => {
  assert.equal(UNITS_PER_SLICE, FX.unitsPerSlice);
  assert.deepEqual(SM.map(sizeOf), FX.sizes);
  // 8 map units per 100 units of work on every lane (anatomy.py SM_UNIT).
  for (const r of SM) near(unitWidth(r) * 100, 8);
});

test("one cell per SM slice, filled left to right to the delivered share", () => {
  const s = step("running");
  const fills = SM.map((r, i) => cellsFor(r, s.deliveredUnits[i], FX.sizes[i]));
  assert.deepEqual(fills.map((c) => c.length), [2, 2, 2, 1]);
  // 122 of 200: the first cell is full and the second is 22% full.
  near(fills[0][0].fill, 1);
  near(fills[0][1].fill, 0.22);
  near(fills[2][1].fill, 0.4);
  near(fills[3][0].fill, 0.28);
  // The filled share of each block is delivered / size: 61%, 75%, 70%, 28%.
  const share = fills.map((cells) => sum(cells.map((c) => c.fill)) / cells.length);
  [0.61, 0.75, 0.7, 0.28].forEach((want, i) => near(share[i], want));
  // Cells tile the block exactly.
  fills.forEach((cells, i) => {
    near(cells[0].x, SM[i].x);
    near(sum(cells.map((c) => c.w)), SM[i].w);
  });
});

test("a fill never leaves 0..1, whatever is delivered", () => {
  for (const d of [-5, 0, 1, 199, 200, 201, 5000]) {
    for (const c of cellsFor(SM[0], d, 200)) assert.ok(c.fill >= 0 && c.fill <= 1);
  }
  assert.deepEqual(cellsFor({ x: 0, w: 0, smSlices: 0 }, 10, 0), []);
});

test("saturate: 210 idle units are hatched on lanes 1, 3 and 4, the engine's 30%", () => {
  const s = step("saturate");
  const idle = idleUnits({
    phases: s.instancePhases,
    demand: s.demandUnits,
    delivered: s.deliveredUnits,
    sizes: FX.sizes,
  });
  assert.deepEqual(idle, [78, 0, 60, 72]);
  assert.equal(sum(idle), 210);
  assert.equal((100 * sum(idle)) / FX.gpuUnits, s.idleCapacityStrandedPercent);
  // The drawn hatching is the same 210 units, measured from its rectangles.
  const marks = marksOf(s);
  const drawn = marks.map((m, i) => units(i, sum(m.hatched.map((h) => h.w))));
  [78, 0, 60, 72].forEach((want, i) => near(drawn[i], want));
  near(sum(drawn), 210);
});

test("saturate: the queue bar stops at instance 2's own edge with 300 behind it", () => {
  const s = step("saturate");
  const q = queueBar(SM[1], s.demandUnits[1], FX.sizes[1], SM[1].x + SM[1].w);
  assert.equal(q.overflow, 300);
  near(q.w, SM[1].w); // 500 asked would be 40 wide; the bar is cut at 16.
  near(q.wallX!, SM[1].x + SM[1].w);
  const marks = marksOf(s);
  assert.deepEqual(marks.map((m) => m.queue?.label ?? null), [null, "+300 queued", null, null]);
  assert.equal(marks[1].queue!.overflow, s.demandUnits[1] - s.deliveredUnits[1]);
});

test("running and steady: nothing hatched, no queue bar", () => {
  for (const phase of ["running", "steady", "recover"]) {
    const s = step(phase);
    const marks = marksOf(s);
    assert.equal(marks.length, 4);
    for (const m of marks) {
      assert.deepEqual(m.hatched, [], `${phase}: lane ${m.idx} is hatched`);
      assert.equal(m.idle, 0);
      assert.equal(m.queue, null, `${phase}: lane ${m.idx} has a queue bar`);
      assert.equal(m.crossed, false);
    }
  }
  assert.deepEqual(
    idleUnits({
      phases: step("running").instancePhases,
      demand: step("running").demandUnits,
      delivered: step("running").deliveredUnits,
      sizes: FX.sizes,
    }),
    [0, 0, 0, 0],
  );
});

test("fault: lane 2 is empty and crossed, the others keep their fill, every ghost is zero", () => {
  const before = marksOf(step("running"));
  const marks = marksOf(step("fault"));
  assert.deepEqual(marks.map((m) => m.crossed), [false, true, false, false]);
  assert.deepEqual(marks[1].filled, []);
  for (const i of [0, 2, 3]) assert.deepEqual(marks[i].filled, before[i].filled);
  for (const m of marks) {
    assert.ok(m.ghost);
    assert.equal(m.ghost.w, 0);
    assert.deepEqual(m.hatched, []);
    assert.equal(m.queue, null);
  }
});

test("the time-slicing outline is 96, 480, 96, 28 on saturate", () => {
  const marks = marksOf(step("saturate"));
  [96, 480, 96, 28].forEach((want, i) => near(units(i, marks[i].ghost!.w), want));
  // It is cut at the band's right edge if it would ever pass it.
  near(ghostBar(SM[0], 5000, 98).w, 98 - SM[0].x);
});

test("the GPU reset: every lane crossed, nothing hatched, nothing queued", () => {
  const marks = marksOf(step("reset", FX.uncontained));
  assert.equal(marks.length, 4);
  for (const m of marks) {
    assert.equal(m.crossed, true);
    assert.deepEqual(m.filled, []);
    assert.deepEqual(m.hatched, []);
    assert.equal(m.queue, null);
    assert.equal(m.ghost!.w, 0);
  }
});

test("an instance that does not exist draws nothing", () => {
  const s = FX.default[2]; // three created, the fourth not yet
  assert.deepEqual(s.instancePhases, ["created", "created", "created", "none"]);
  const marks = marksOf(s);
  assert.deepEqual(marks.map((m) => m.idx), [1, 2, 3]);
  for (const m of marks) {
    assert.deepEqual(m.filled, []);
    assert.deepEqual(m.hatched, []);
    assert.equal(m.ghost, null);
  }
});

test("idle capacity is hatched only while somebody else is waiting", () => {
  const base = { sizes: [200, 200, 200, 100] };
  // Only instance 2 waits: its own idle is nil, the others' is hatched.
  assert.deepEqual(
    idleUnits({ ...base, phases: ["running", "saturated", "created", "none"], demand: [50, 300, 0, 0], delivered: [50, 200, 0, 0] }),
    [150, 0, 200, 0],
  );
  // A faulted instance has no capacity to strand and is not waiting.
  assert.deepEqual(
    idleUnits({ ...base, phases: ["running", "faulted", "running", "running"], demand: [50, 0, 50, 50], delivered: [50, 0, 50, 50] }),
    [0, 0, 0, 0],
  );
  // The only waiting instance does not strand its own idle capacity.
  assert.deepEqual(
    idleUnits({ ...base, phases: ["created", "running", "running", "running"], demand: [90, 10, 10, 10], delivered: [0, 10, 10, 10] }),
    [0, 190, 190, 90],
  );
});

test("no mark from one lane crosses into another lane's band, on any step", () => {
  for (const [name, trace] of [["default", FX.default], ["uncontained", FX.uncontained]] as const) {
    trace.forEach((s, n) => {
      for (const m of marksOf(s)) {
        const lane = SM[m.idx - 1];
        const rects = [...m.cells, ...m.filled, ...m.hatched];
        if (m.ghost) rects.push(m.ghost);
        if (m.queue) rects.push(m.queue, m.queue.wall);
        for (const r of rects) {
          const where = `${name} step ${n} lane ${m.idx}`;
          assert.ok(r.y >= lane.y && r.y + r.h <= lane.y + lane.h, `${where}: leaves the band vertically`);
          assert.ok(r.x >= lane.x - 0.3 && r.x + r.w <= FX.bandRight[m.idx - 1] + 0.3, `${where}: leaves the band sideways`);
        }
        // Lanes do not share a row: every other lane's band is clear of this one's.
        SM.forEach((o, j) => {
          if (j !== m.idx - 1) assert.ok(o.y >= lane.y + lane.h || o.y + o.h <= lane.y);
        });
      }
    });
  }
});

test("the unfilled part of a cell starts where its fill ends", () => {
  const cells = cellsFor(SM[0], 122, 200);
  const rest = unfilledRects(cells);
  assert.equal(rest.length, 1);
  near(rest[0].x, cells[1].x + cells[1].w * 0.22);
  near(rest[0].w, cells[1].w * 0.78);
});

test("the aria sentence carries the spec's clause for instance 2", () => {
  const said = wallSentence(marksOf(step("saturate")));
  assert.ok(
    said.includes("instance 2 delivers 200 of 500 asked; 300 queued; 210 idle units elsewhere it cannot use; 480 under time-slicing"),
    said,
  );
  assert.ok(said.includes("instance 1 delivers 122 of 122 asked; 78 idle units it cannot lend; 96 under time-slicing"), said);
  const fault = wallSentence(marksOf(step("fault")));
  assert.ok(fault.includes("instance 2 faulted and delivers nothing"), fault);
  assert.ok(fault.includes("instance 1 delivers 122 of 122 asked; 0 under time-slicing"), fault);
  assert.equal(
    wallSentence(marksOf(step("running"))),
    "instance 1 delivers 122 of 122 asked. instance 2 delivers 150 of 150 asked. instance 3 delivers 140 of 140 asked. instance 4 delivers 28 of 28 asked",
  );
});

test("the power cap: each lane's lost share is drawn, and none of it counts as idle", () => {
  const s = step("capped", FX.power);
  const marks = marksOf(s);
  marks.forEach((m, i) => {
    near(units(i, sum(m.lostCells.map((c) => c.w))), s.lostUnits![i]);
    // Delivered plus lost is the instance's whole size here, with no gap.
    near(units(i, sum(m.filled.map((c) => c.w)) + sum(m.lostCells.map((c) => c.w))), FX.sizes[i]);
    assert.deepEqual(m.hatched, []);
    assert.equal(m.queue, null);
  });
  const said = wallSentence(marks);
  assert.ok(said.includes("instance 4 delivers 87.5 of 100 asked; 12.5 lost to the GPU's power cap"), said);
  assert.ok(!said.includes("queued") && !said.includes("idle"), said);
});

test("nothing is lost on any step where the clock is full", () => {
  for (const s of [...FX.default, ...FX.uncontained, ...FX.power.filter((x) => x.clockFactor === 1)]) {
    for (const m of marksOf(s)) assert.deepEqual(m.lostCells, []);
  }
  assert.deepEqual(lostRects(SM[0], 200, 0, 200), []);
});
