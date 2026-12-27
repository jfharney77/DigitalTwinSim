// DCI-364: the per-pin current panel's helpers, on the engine's own sharing
// rows (backend/tests/test_engine.py keeps fixtures/sharing.json equal to
// sharing_table()).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

import {
  BAR_SCALE_AMPS,
  barLabel,
  cardReading,
  evenShareAmps,
  heatLabel,
  panelMode,
  panelSummary,
  pinBars,
  ratingFraction,
  totalWireHeat,
  wireLook,
  wireTint,
} from "../src/pinGlyphs.ts";
import type { SharingLike } from "../src/pinGlyphs.ts";

const rows: SharingLike[] = JSON.parse(
  readFileSync(new URL("./fixtures/sharing.json", import.meta.url), "utf8"),
);
const even = rows.find((r) => r.id === "even")!;
const uneven = rows.find((r) => r.id === "uneven")!;
const near = (a: number, b: number, tol: number) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

test("even contacts: six bars at 7.82 A, none over 9.2 A", () => {
  const bars = pinBars(even);
  assert.deepEqual(bars.map((b) => b.amps), [7.82, 7.82, 7.82, 7.82, 7.82, 7.82]);
  assert.deepEqual(bars.map((b) => b.pin), [1, 2, 3, 4, 5, 6]);
  assert.equal(bars.filter((b) => b.over).length, 0);
  near(bars[0].fraction, 7.82 / 20, 1e-12);
});

test("uneven contacts: exactly two bars cross the rating", () => {
  const bars = pinBars(uneven);
  assert.deepEqual(bars.map((b) => b.amps), [19.85, 19.85, 1.8, 1.8, 1.8, 1.8]);
  assert.deepEqual(bars.map((b) => b.over), [true, true, false, false, false, false]);
  assert.ok(bars.every((b) => b.fraction <= 1));
  assert.ok(bars[0].fraction > ratingFraction(uneven.pinRatingAmps));
  assert.ok(bars[2].fraction < ratingFraction(uneven.pinRatingAmps));
});

test("the bars are the API's amps, not a recomputation", () => {
  for (const row of rows) {
    assert.deepEqual(pinBars(row).map((b) => b.amps), row.pinAmps);
  }
  // A row whose amps disagree with its resistances is still drawn as sent.
  const odd = { ...uneven, pinAmps: [1, 2, 3, 4, 5, 6] };
  assert.deepEqual(pinBars(odd).map((b) => b.amps), [1, 2, 3, 4, 5, 6]);
});

test("the rating tick sits at 9.2 of 20 A", () => {
  assert.equal(BAR_SCALE_AMPS, 20);
  assert.equal(even.pinRatingAmps, 9.2);
  near(ratingFraction(9.2), 0.46, 1e-12);
});

test("the card's one reading is 46.92 A in both cases", () => {
  assert.equal(cardReading(even), 46.92);
  assert.equal(cardReading(uneven), 46.92);
});

test("the even share is read from the even row", () => {
  assert.equal(evenShareAmps(rows), 7.82);
  assert.equal(evenShareAmps([uneven]), null);
});

test("wire heat: 6.44 times on the two hot wires, 0.053 on the four cold", () => {
  const tint = wireTint(uneven, 7.82);
  near(tint[0], 6.44, 0.005);
  near(tint[1], 6.44, 0.005);
  for (const cold of tint.slice(2)) near(cold, 0.053, 0.0005);
  assert.deepEqual(wireTint(even, 7.82), [1, 1, 1, 1, 1, 1]);
});

test("the six wires together: 2.18 times the even total", () => {
  near(totalWireHeat(uneven, 7.82), 2.18, 0.005);
  assert.equal(totalWireHeat(even, 7.82), 1);
});

test("a wire's look is clamped: neutral at the even share, full at six times", () => {
  assert.deepEqual(wireLook(1), { hot: 0, strength: 1 });
  assert.equal(wireLook(6.44).hot, 1);
  assert.equal(wireLook(100).hot, 1);
  assert.equal(wireLook(0).hot, 0);
  near(wireLook(0.053).strength, 0.3371, 0.0001);
  assert.ok(wireLook(0.053).strength < wireLook(1).strength);
});

test("the panel follows the step: empty, partial, full", () => {
  assert.equal(panelMode(0, even), "empty");
  assert.equal(panelMode(undefined, even), "empty");
  assert.equal(panelMode(318, even), "partial");
  assert.equal(panelMode(563, even), "full");
  assert.equal(even.connectorWatts, 563);
});

test("accessible names", () => {
  assert.equal(barLabel(pinBars(uneven)[0], 9.2), "pin 1, 19.85 amps, rating 9.2 amps, over the rating");
  assert.equal(barLabel(pinBars(uneven)[2], 9.2), "pin 3, 1.80 amps, rating 9.2 amps");
  assert.equal(barLabel(pinBars(even)[5], 9.2), "pin 6, 7.82 amps, rating 9.2 amps");
  assert.equal(heatLabel(6.443), "6.4×");
  assert.equal(heatLabel(1), "1.0×");
  assert.equal(heatLabel(0.053), "0.05×");
  assert.match(panelSummary(uneven, 7.82, "full"), /2 of 6 are over it\. The card reads 46\.92 amps/);
  assert.match(panelSummary(uneven, 7.82, "full"), /2\.2 times the heat/);
  assert.match(panelSummary(even, 7.82, "full"), /0 of 6 are over it\. The card reads 46\.92 amps/);
  assert.match(panelSummary(even, 7.82, "empty"), /No current flows/);
});
