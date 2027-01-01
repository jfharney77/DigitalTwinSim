// The arithmetic behind the supply bars, the gauge and the verdict table. Run
// with `npm test`. The fixture is GET /api/feed at level 3, kept equal to the
// backend by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { byOutlet, describeState, flipText, gauge, supplyBars, verdictAt, verdictText } from "../src/feedBars.ts";
import type { FeedResponse } from "../src/types.ts";

const feed = JSON.parse(
  readFileSync(new URL("./fixtures/feed.json", import.meta.url), "utf8"),
) as FeedResponse;
const at = (phase: string) => feed.trace.find((s) => s.phase === phase)!;

test("the bars on the supplies add to what is carried, on every step", () => {
  for (const s of feed.trace) {
    const bars = supplyBars(s, 2);
    assert.equal(bars.length, 2);
    const sum = bars.reduce((t, b) => t + b.carried, 0);
    assert.ok(Math.abs(sum - s.carriedWatts) <= 1, s.phase);
    for (const b of bars) assert.ok(b.fill >= 0 && b.fill <= 1);
    assert.equal(bars.filter((b) => b.present).length, s.suppliesPresent);
  }
});

test("only the low-line pull fills a supply to the top", () => {
  const full = feed.trace.filter((s) => supplyBars(s, 2).some((b) => b.full)).map((s) => s.phase);
  assert.deepEqual(full, ["full-pull-low"]);
});

test("the pulled supply is drawn empty", () => {
  const [one, two] = supplyBars(at("light-pull"), 2);
  assert.equal(one.present, true);
  assert.equal(two.present, false);
  assert.equal(two.carried, 0);
});

test("when the feed changes, the one-supply line crosses the bar and the bar stays", () => {
  const high = gauge(at("full-build"), 4800);
  const low = gauge(at("low-line"), 4800);
  assert.equal(high.build, low.build);
  assert.ok(high.one > high.build);
  assert.ok(low.one < low.build && low.pair > low.build);
  assert.equal(high.verdict, "one supply carries it, 112 W spare");
  assert.equal(low.verdict, "one supply is 888 W short");
});

test("the map's description says what is missing", () => {
  assert.match(describeState(at("standby")), /not running yet/);
  assert.match(describeState(at("full-build")), /^Two supplies on a 200 to 240 V feed; each gives 1,144 W of 2,400 W\.$/);
  assert.match(describeState(at("full-pull-low")), /^One supply on a 100 to 120 V feed; .*888 W of it has no supply\.$/);
});

test("the table has a cell for every build, supply and voltage", () => {
  for (const b of feed.builds)
    for (const s of feed.supplies)
      for (const l of ["high", "low"] as const) {
        const v = verdictAt(feed.matrix, b.id, s.id, l);
        assert.ok(v, `${b.id} ${s.id} ${l}`);
        assert.match(verdictText(v), v.rated ? (v.redundant ? /^yes/ : /^no/) : /^not rated$/);
      }
  assert.equal(verdictText(verdictAt(feed.matrix, "full", "2400", "low")!), "no, 888 W short");
  assert.equal(flipText(verdictAt(feed.matrix, "full", "2400", "low")!), "no estimate changes it");
  assert.equal(flipText(verdictAt(feed.matrix, "full", "2400", "high")!), "flips at 1.13 × the estimates");
  assert.equal(flipText(verdictAt(feed.matrix, "full", "2800", "low")!), "");
});

test("the full build is above one supply's bar on low voltage and below it on high, whichever is in use", () => {
  for (const phase of ["full-build", "low-line"]) {
    const s = at(phase);
    const [high, low] = byOutlet(s, feed.supplies);
    assert.ok(high.output! >= s.buildWatts && high.carries, phase);
    assert.ok(low.output! < s.buildWatts && !low.carries, phase);
    assert.equal([high, low].find((o) => o.here)!.line, s.line);
    assert.equal([high, low].find((o) => o.here)!.output, s.singleSupplyWatts);
  }
  const unrated = feed.supplies.find((r) => r.lowLineWatts === null)!;
  assert.equal(byOutlet({ ...at("full-build"), supplyId: unrated.id }, feed.supplies)[1].output, null);
});
