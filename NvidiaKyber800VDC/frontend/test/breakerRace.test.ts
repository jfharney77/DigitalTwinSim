// DCI-258: the breaker's-race section's pure helpers. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  fmtAmps,
  fmtI2t,
  fmtJoules,
  fmtSeconds,
  interruptedPoints,
  pickCell,
  pickOpening,
  pickSpread,
  spreadSentence,
  unprotectedPoints,
  xOf,
  yOf,
} from "../src/breakerRace.ts";
import type { Frame } from "../src/breakerRace.ts";
import type { RaceCell, RaceOpening, RaceSpread } from "../src/types.ts";

const opening = (delayUs: number, openUs: number, openAmps: number): RaceOpening => ({
  delayUs,
  tripUs: openUs - delayUs,
  openUs,
  openAmps,
  linearAmps: 2500 + 800 * delayUs,
  inductorJoules: 0.5e-6 * openAmps * openAmps,
  capReleasedJoules: 8.4,
  resistorJoules: 0.14,
  capVolts: 797,
  letThrough: 28.6,
});

const cell: RaceCell = {
  capMf: 4,
  loopUh: 1,
  regime: "underdamped",
  slopeAmpsPerUs: 800,
  zOhms: 0.0158,
  damping: 0.158,
  peakAmps: 40357.5,
  peakUs: 90.44,
  storedJoules: 1280,
  samples: [
    { t: 1e-7, amps: 80, capVolts: 800 },
    { t: 1e-6, amps: 798, capVolts: 800 },
    { t: 4e-6, amps: 3170, capVolts: 798 },
    { t: 1e-5, amps: 7780, capVolts: 790 },
    { t: 9e-5, amps: 40357, capVolts: 200 },
    { t: 1e-2, amps: 0, capVolts: 0 },
  ],
  sscb: [opening(1, 4.15, 3284.2), opening(2, 5.15, 4063.68)],
  mccb: { openMs: 20, peakAmps: 40357.5, capLetThrough: 256000, rectifierLetThrough: 70312.5, energyJoules: 1280 },
};

const frame: Frame = {
  width: 600, height: 230, padLeft: 60, padRight: 10, padTop: 10, padBottom: 20,
  tMin: 1e-7, tMax: 3e-2, yMax: 45000,
};

test("a cell and an opening are picked by exact choice, or not at all", () => {
  assert.equal(pickCell([cell], 4, 1), cell);
  assert.equal(pickCell([cell], 8, 1), null);
  assert.equal(pickOpening(cell, 2)?.openAmps, 4063.68);
  assert.equal(pickOpening(cell, 5), null);
});

test("currents, energies, times and let-through print at a readable precision", () => {
  assert.equal(fmtAmps(4063.68), "4.06 kA");
  assert.equal(fmtAmps(40357.5), "40.4 kA");
  assert.equal(fmtAmps(798), "798 A");
  assert.equal(fmtJoules(8.25675), "8.3 J");
  assert.equal(fmtJoules(1280), "1,280 J");
  assert.equal(fmtSeconds(5.15099e-6), "5.15 µs");
  assert.equal(fmtSeconds(0.02), "20 ms");
  assert.equal(fmtI2t(28.5618), "28.6 A²s");
  assert.equal(fmtI2t(256000), "256,000 A²s");
});

test("the time axis is logarithmic and clamps to the frame", () => {
  assert.equal(xOf(1e-7, frame), 60);
  assert.equal(xOf(3e-2, frame), 590);
  assert.equal(xOf(1e-9, frame), 60);
  assert.equal(xOf(1, frame), 590);
  // Each decade is the same width.
  const decade = xOf(1e-5, frame) - xOf(1e-6, frame);
  assert.ok(Math.abs(xOf(1e-3, frame) - xOf(1e-4, frame) - decade) < 1e-9);
  assert.equal(yOf(0, frame), 210);
  assert.equal(yOf(45000, frame), 10);
});

test("the unprotected curve runs flat to the right edge after it dies", () => {
  const pts = unprotectedPoints(cell.samples, frame).split(" ");
  assert.equal(pts.length, cell.samples.length + 1);
  assert.equal(pts[pts.length - 1], "590.0,210.0");
});

test("the interrupted curve stops at the opening and drops to zero", () => {
  const o = pickOpening(cell, 2)!;
  const pts = interruptedPoints(cell.samples, o, frame).split(" ");
  // Three samples before 5.15 µs, then the opening point, then zero.
  assert.equal(pts.length, 5);
  const [xOpen, yOpen] = pts[3].split(",").map(Number);
  const [xZero, yZero] = pts[4].split(",").map(Number);
  assert.equal(xOpen, xZero);
  assert.equal(yZero, 210);
  assert.ok(yOpen < yZero && yOpen > yOf(cell.peakAmps, frame));
  // It never reaches the unprotected peak.
  assert.ok(pts.every((p) => Number(p.split(",")[1]) >= yOpen));
});

test("the spread sentence quotes the backend's spread and peaks", () => {
  const spreads: RaceSpread[] = [
    { loopUh: 1, delayUs: 2, leastAmps: 4060.21, mostAmps: 4065.42, spreadPercent: 0.128, leastPeakAmps: 30361.8, mostPeakAmps: 52553.2 },
    { loopUh: 1, delayUs: 1, leastAmps: 3282.87, mostAmps: 3284.87, spreadPercent: 0.061, leastPeakAmps: 30361.8, mostPeakAmps: 52553.2 },
  ];
  assert.equal(pickSpread(spreads, 2, 2), null);
  assert.equal(
    spreadSentence(pickSpread(spreads, 1, 2)!, [2, 4, 8]),
    "From 2 to 8 mF at this inductance and delay, the unprotected peak goes from 30.4 kA to 52.6 kA and the opening current moves by 0.1%.",
  );
  assert.match(spreadSentence(pickSpread(spreads, 1, 1)!, [2, 4, 8]), /moves by 0\.06%\.$/);
});
