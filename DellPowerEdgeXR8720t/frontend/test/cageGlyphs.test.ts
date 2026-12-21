// DCI-311: the arithmetic behind SledView's cages, lock ring and sector
// badges. Run with `npm test` (node --test). The traces, the cage jobs and
// the map are saved from the engine and kept current by
// backend/tests/test_cages.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  badges,
  cages,
  isFronthaul,
  litCages,
  regionSummary,
  ring,
} from "../src/cageGlyphs.ts";
import type { Cage, ClockState } from "../src/cageGlyphs.ts";

type Step = ClockState & { step: number; phase: string };
type Region = { id: string; label: string; x: number; y: number; w: number; h: number };
const fx = JSON.parse(
  readFileSync(new URL("./fixtures/cages.json", import.meta.url), "utf8"),
) as {
  cages: { cageJobs: Record<string, string[]>; sectors: number; transportLinksUp: Record<string, number[]> };
  traces: Record<string, Step[]>;
  regions: Region[];
};
const { cageJobs, sectors, transportLinksUp } = fx.cages;
const BASE = fx.traces.baseline;

function drawn(scenario: string, i: number): Cage[] {
  const s = fx.traces[scenario][i];
  const lit = litCages(cageJobs, s.fronthaulLinksUp, transportLinksUp[scenario][i]);
  return fx.regions.flatMap((r) => (cageJobs[r.id] ? cages(r, cageJobs[r.id], lit[r.id]) : []));
}

test("step 3: no cage lit, ring open, no ties", () => {
  assert.equal(drawn("baseline", 3).filter((c) => c.lit).length, 0);
  assert.deepEqual(ring(BASE[3]), { arc: 0, holdover: false, ties: "none" });
});

test("step 4: the two transport cages light first, half a ring", () => {
  const lit = drawn("baseline", 4).filter((c) => c.lit);
  assert.deepEqual(lit.map((c) => [c.region, c.job]), [
    ["ports-embedded", "transport"],
    ["ports-embedded", "transport"],
  ]);
  assert.deepEqual(ring(BASE[4]), { arc: 0.5, holdover: false, ties: "transport" });
});

test("steps 4 and 5 differ: half ring, then full ring", () => {
  assert.equal(ring(BASE[5]).arc, 1);
  assert.notDeepEqual(ring(BASE[4]), ring(BASE[5]));
  assert.deepEqual(drawn("baseline", 4), drawn("baseline", 5));
});

test("step 6: twenty lit, a closed ring, every tie", () => {
  const all = drawn("baseline", 6);
  assert.equal(all.filter((c) => c.lit).length, 20);
  assert.equal(all.filter((c) => c.lit && isFronthaul(c.job)).length, 18);
  assert.deepEqual(ring(BASE[6]), { arc: 1, holdover: false, ties: "all" });
});

test("24 cages on every step of every scenario, and the 4 spare never light", () => {
  for (const [id, trace] of Object.entries(fx.traces)) {
    trace.forEach((_, i) => {
      const all = drawn(id, i);
      assert.equal(all.length, 24, `${id} step ${i}`);
      const spare = all.filter((c) => c.job === "spare");
      assert.equal(spare.length, 4);
      assert.ok(spare.every((c) => !c.lit), `${id} step ${i}`);
    });
  }
});

test("step 8: three badges on air and none unsynced", () => {
  const b = badges(BASE[8], sectors);
  assert.deepEqual(b.map((x) => x.look), ["on-air", "on-air", "on-air"]);
  assert.ok(b.every((x) => !x.unsynced));
  assert.deepEqual(badges(BASE[7], sectors).map((x) => x.look), ["off", "off", "off"]);
});

test("no badge is plain on air while the ring is not closed, in any scenario", () => {
  for (const [id, trace] of Object.entries(fx.traces)) {
    for (const s of trace) {
      const r = ring(s);
      for (const b of badges(s, sectors)) {
        if (b.look === "on-air") assert.equal(r.arc, 1, `${id} step ${s.step}`);
        // The served traces mute before they would transmit outside the budget.
        assert.notEqual(b.look, "unsynced", `${id} step ${s.step}`);
        if (b.look === "holding") assert.ok(r.holdover, `${id} step ${s.step}`);
      }
    }
  }
});

test("holdover: the ring opens, the badges hold, and the plain crystal mutes", () => {
  const ocxo = fx.traces["timing-loss"];
  const ptpLost = ocxo.find((s) => s.phase === "ptp-lost")!;
  assert.deepEqual(ring(ptpLost), { arc: 0.5, holdover: true, ties: "all" });
  const alone = ocxo.find((s) => s.phase === "synce-lost")!;
  assert.deepEqual(ring(alone), { arc: 0, holdover: true, ties: "fronthaul" });
  assert.deepEqual(badges(alone, sectors).map((b) => b.look), ["holding", "holding", "holding"]);
  const muted = fx.traces["timing-loss-tcxo"].find((s) => s.phase === "muted")!;
  assert.deepEqual(badges(muted, sectors).map((b) => b.look), ["off", "off", "off"]);
  const back = ocxo[ocxo.length - 1];
  assert.deepEqual(ring(back), { arc: 1, holdover: false, ties: "all" });
});

test("a trace that put a sector on air with an open ring draws it red", () => {
  const early: ClockState = { ...BASE[4], sectorsOnAir: 3, unsyncedSectors: 0 };
  assert.deepEqual(badges(early, sectors).map((b) => b.look), ["unsynced", "unsynced", "unsynced"]);
  // Past the budget in holdover: the trace's own counter turns the badge red.
  const late: ClockState = { ...BASE[8], timingLocked: false, frequencyLocked: false, inHoldover: true, unsyncedSectors: 2 };
  assert.deepEqual(badges(late, sectors).map((b) => b.look), ["unsynced", "unsynced", "holding"]);
});

test("the cages sit inside their region, under the label, without touching", () => {
  const all = drawn("baseline", 8);
  for (const r of fx.regions) {
    const mine = all.filter((c) => c.region === r.id);
    if (mine.length === 0) continue;
    assert.equal(mine.length, 8);
    for (const c of mine) {
      assert.ok(c.x >= r.x && c.x + c.w <= r.x + r.w + 1e-9);
      assert.ok(c.y >= r.y + 3.2 && c.y + c.h <= r.y + r.h, `${r.id} cage ${c.index}`);
      assert.ok(Math.abs(c.h / c.w - 0.6) < 1e-9);
    }
    for (const a of mine) for (const b of mine) {
      if (a.index >= b.index) continue;
      const apart = a.x + a.w <= b.x - 0.39 || b.x + b.w <= a.x - 0.39 || a.y + a.h <= b.y - 0.39;
      assert.ok(apart, `${r.id} cages ${a.index} and ${b.index}`);
    }
  }
});

test("the counts reach a screen reader", () => {
  const s = BASE[6];
  const lit = litCages(cageJobs, s.fronthaulLinksUp, transportLinksUp.baseline[6]);
  assert.equal(regionSummary("OCP", cageJobs["ocp-1"], lit["ocp-1"]), "OCP: 8 cages, 8 of 8 fronthaul links up");
  assert.equal(
    regionSummary("8x SFP28", cageJobs["ports-embedded"], lit["ports-embedded"]),
    "8x SFP28: 8 cages, 2 of 2 fronthaul links up, 2 of 2 transport links up, 4 spare",
  );
});
