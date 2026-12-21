// DCI-350: the arithmetic and layout behind PlatformView's waiting pile, age
// tags and backfill crossing. Run with `npm test` (node --test). The traces
// and map are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  FOLD_ABOVE,
  GROUP,
  ageTags,
  ageText,
  batches,
  delivered,
  deliveredCaption,
  describeBacklog,
  gapGeometry,
  pileCaption,
  pileLayout,
  withheld,
} from "../src/backlogGlyphs.ts";
import type { PipelineState, PlatformRegion } from "../src/types.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/backlog.json", import.meta.url), "utf8"),
) as {
  pointsPerInterval: number;
  healthy: PipelineState[];
  scenario: PipelineState[];
  regions: PlatformRegion[];
};
const PPI = fx.pointsPerInterval;
const at = (phase: string) => fx.scenario.find((s) => s.phase === phase)!;
const prevOf = (s: PipelineState) => (s.step > 0 ? fx.scenario[s.step - 1] : null);
const MARGIN = 2.5; // PlatformView's
const gw = fx.regions.find((r) => r.kind === "gateway")!;
const ing = fx.regions.find((r) => r.kind === "ingest")!;
const geo = gapGeometry(gw, ing, MARGIN);

test("the pile is the trace's backlog in batches", () => {
  const phases = ["collect", "blocked", "starved", "stale", "repair", "backfill"];
  assert.deepEqual(phases.map((p) => batches(at(p), PPI)), [1, 1, 3, 24, 30, 0]);
  for (const s of fx.scenario) assert.equal(batches(s, PPI) * PPI, s.backlogPoints, s.phase);
  for (const s of fx.healthy) assert.equal(batches(s, PPI), 0);
  assert.equal(batches(at("stale"), 0), 0);
  assert.equal(batches(null, PPI), 0);
});

test("the backfill count is the step's own rise in data points", () => {
  for (const s of fx.scenario) {
    const d = delivered(prevOf(s), s, PPI);
    if (s.phase === "backfill") assert.deepEqual(d, { batches: 31, points: 161200 });
    else assert.deepEqual(d, { batches: 0, points: 0 }, s.phase);
  }
  // The healthy path's data points rise with nothing ever waiting: no crossing.
  fx.healthy.forEach((s, i) =>
    assert.equal(delivered(i > 0 ? fx.healthy[i - 1] : null, s, PPI).batches, 0),
  );
});

test("age tags appear only while the cloud is without data, and show that value", () => {
  for (const s of fx.healthy) assert.deepEqual(ageTags(s, fx.regions), []);
  const minutes = (p: string) => ageTags(at(p), fx.regions).map((t) => t.minutes);
  for (const [p, m] of [["handshake", 1], ["collect", 5], ["blocked", 5], ["starved", 15], ["stale", 120], ["repair", 150]] as const) {
    assert.deepEqual(minutes(p), [m, m, m], p);
  }
  for (const p of ["register", "backfill", "analyze", "resume"]) assert.deepEqual(minutes(p), [], p);
  assert.deepEqual(
    ageTags(at("stale"), fx.regions).map((t) => t.id),
    ["ingest", "analytics", "insight"],
  );
});

test("a tag is in the failed tint exactly when the trace withholds the score", () => {
  for (const s of fx.scenario) {
    for (const t of ageTags(s, fx.regions)) assert.equal(t.withheld, s.scoreState !== "fresh");
  }
  assert.ok(withheld(at("stale")));
  assert.ok(!withheld(at("resume")));
  const fresh = { ...at("stale"), scoreState: "fresh" as const };
  assert.deepEqual(ageTags(fresh, fx.regions).map((t) => t.withheld), [false, false, false]);
});

test("the pile folds into groups of six past twelve", () => {
  assert.equal(FOLD_ABOVE, 12);
  assert.equal(GROUP, 6);
  const shape = (n: number) => pileLayout(n, geo.customer).notches.map((x) => x.count);
  assert.deepEqual(shape(1), [1]);
  assert.deepEqual(shape(3), [1, 1, 1]);
  assert.equal(shape(12).length, 12);
  assert.deepEqual(shape(13), [6, 6, 1]);
  assert.deepEqual(shape(24), [6, 6, 6, 6]);
  assert.deepEqual(shape(30), [6, 6, 6, 6, 6]);
  assert.deepEqual(shape(31), [6, 6, 6, 6, 6, 1]);
  assert.ok(!pileLayout(12, geo.customer).folded);
  assert.ok(pileLayout(24, geo.customer).folded && pileLayout(30, geo.customer).folded);
  assert.deepEqual(pileLayout(0, geo.customer).notches, []);
  for (const n of [1, 3, 12, 13, 24, 30, 31, 500]) {
    assert.equal(pileLayout(n, geo.customer).notches.reduce((a, x) => a + x.count, 0), n);
  }
});

test("neither column touches a block, the cross or the break label, whatever the count", () => {
  // The break label's baseline sits 1.2 above the blocks; the cross spans
  // 1.1 either side of the link.
  assert.equal(geo.right - geo.left, 4);
  for (const box of [geo.customer, geo.cloud]) {
    assert.ok(box.x >= geo.left + 0.6 - 1e-9 && box.x + box.w <= geo.right - 0.6 + 1e-9);
    for (const n of [1, 3, 12, 13, 24, 30, 31, 200, 5000]) {
      const pile = pileLayout(n, box);
      // Room above the top notch for the fold count (1.15 high) under the blocks' top edge.
      assert.ok(pile.top >= geo.top + 2.2 - 1e-9, `${n}: top ${pile.top}`);
      for (const x of pile.notches) {
        assert.ok(x.y + x.h <= geo.linkY - 1.6 + 1e-9, `${n}: over the cross`);
        assert.ok(x.h > 0 && x.w === box.w);
      }
      for (let i = 1; i < pile.notches.length; i += 1) {
        assert.ok(pile.notches[i].y + pile.notches[i].h <= pile.notches[i - 1].y + 1e-9);
      }
    }
  }
  assert.ok(geo.customer.x + geo.customer.w <= geo.cloud.x);
  // A narrower gap still gives a column inside it.
  const tight = gapGeometry(gw, { ...ing, x: gw.x + gw.w + 2.4 }, MARGIN);
  assert.ok(tight.colW >= 0.4 && tight.customer.x + tight.colW <= tight.right);
});

test("the caption keeps the caveat at every level", () => {
  for (const level of [1, 2, 3, 4, 5]) {
    const [first, second] = pileCaption(156000, level);
    assert.match(first, /^156,000 /);
    assert.match(second, /may keep less|varies by product/);
    const d = deliveredCaption(31, 161200, level);
    assert.match(d[0], /^31 batches delivered \(161,200 /);
    assert.equal(d[1], second);
  }
  assert.equal(pileCaption(156000, 3)[0], "156,000 measurements waiting on this side");
});

test("tag text changes register, not the number", () => {
  assert.deepEqual(ageText(120, 3), ["newest data", "120 min old"]);
  assert.deepEqual(ageText(120, 1), ["newest data", "2 hours old"]);
  assert.deepEqual(ageText(150, 2), ["newest data", "2.5 hours old"]);
  assert.deepEqual(ageText(60, 1), ["newest data", "1 hour old"]);
  assert.deepEqual(ageText(1, 1), ["newest data", "1 minute old"]);
  assert.deepEqual(ageText(15, 2), ["newest data", "15 minutes old"]);
  assert.deepEqual(ageText(120, 5), ["staleness", "120 min"]);
  assert.deepEqual(ageText(15, 4), ["newest data", "15 min old"]);
});

test("the description for a screen reader says what the marks say", () => {
  assert.equal(
    describeBacklog(prevOf(at("repair")), at("repair"), PPI),
    "30 batches waiting on the customer's side; the cloud's newest data is 150 minutes old (illustrative; a real system may keep less).",
  );
  assert.match(describeBacklog(prevOf(at("backfill")), at("backfill"), PPI), /^31 batches delivered to the cloud/);
  assert.match(describeBacklog(prevOf(at("handshake")), at("handshake"), PPI), /^The cloud's newest data is 1 minute old/);
  for (const s of fx.healthy) assert.equal(describeBacklog(null, s, PPI), "");
});
