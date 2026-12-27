// DCI-283: the ride-through helpers, checked without a DOM (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  ROOM_DEFAULTS, axis, duration, gaugeText, linePath, lowerFirst, onUpsName, shownLines, withRoom, yOf,
} from "../src/rideThrough.ts";
import type { RideThroughVariant, RoomLine } from "../src/types.ts";

const LINES: RoomLine[] = [
  { id: "recommended", label: "ASHRAE recommended", tempC: 27 },
  { id: "a1", label: "ASHRAE A1 allowable", tempC: 32 },
  { id: "a2", label: "ASHRAE A2 allowable", tempC: 35 },
  { id: "shutdown", label: "inlet power-off (estimate)", tempC: 55 },
];

function variant(air: number[], left: (number | null)[]): RideThroughVariant {
  return {
    onUps: "none", airC: air, metalC: air, coilWaterC: air, loopWaterC: air,
    rowHeatW: air.map(() => 14000), rideThroughS: left,
    peakAirC: Math.max(...air), peakAfterS: 0, crossings: [], unbroken: [],
    server: { throttleAfterS: null, shutdownAfterS: null, shutdownReason: "", peakFanRpmPct: 50, peakRowHeatW: 14000 },
    couplingResidualK: 0,
  };
}

test("durations read in seconds under two minutes and minutes above", () => {
  assert.equal(duration(47.5), "48 s");
  assert.equal(duration(119.4), "119 s");
  assert.equal(duration(383.2), "6.4 min");
  assert.equal(duration(4546), "75.8 min");
  assert.equal(duration(null), "not reached");
  assert.equal(duration(undefined), "not reached");
});

test("the axis always holds the three ASHRAE lines and grows for a hot room", () => {
  assert.deepEqual(axis([variant([22, 23.8], [null, null])], 22), [20, 40]);
  assert.deepEqual(axis([variant([22, 38.5], [null, null])], 22), [20, 40]);
  assert.deepEqual(axis([variant([22, 55.2], [null, null])], 22), [20, 60]);
  assert.deepEqual(shownLines(LINES, 40).map((l) => l.tempC), [27, 32, 35]);
  assert.deepEqual(shownLines(LINES, 60).map((l) => l.tempC), [27, 32, 35, 55]);
});

test("yOf puts the bottom of the axis at the bottom and clamps", () => {
  assert.equal(yOf(20, 20, 40, 100), 100);
  assert.equal(yOf(40, 20, 40, 100), 0);
  assert.equal(yOf(30, 20, 40, 100), 50);
  assert.equal(yOf(99, 20, 40, 100), 0);
});

test("linePath thins the series and keeps its last point", () => {
  const series = Array.from({ length: 12 }, (_, i) => 20 + i);
  const d = linePath(series, 110, 100, 20, 40, 5);
  assert.equal(d, "M0.0,100.0 L50.0,75.0 L100.0,50.0 L110.0,45.0");
  assert.equal(linePath([], 110, 100, 20, 40), "");
  assert.equal(linePath([30], 110, 100, 20, 40), "M0.0,50.0");
});

test("the gauge names the next line and the time left to it", () => {
  const v = variant([22, 22, 24, 26, 36, 60], [null, null, 30, 15, 200, null]);
  assert.equal(gaugeText(v, LINES, 0, 2, false), "Room air 22.0 °C; cooling running.");
  assert.equal(gaugeText(v, LINES, 2, 2, false), "Room air 24.0 °C; 30 s to 27 °C at the present rate.");
  assert.equal(gaugeText(v, LINES, 4, 2, false), "Room air 36.0 °C; 3.3 min to 55 °C at the present rate.");
  assert.equal(gaugeText(v, LINES, 5, 2, false), "Room air 60.0 °C, not rising.");
  assert.equal(gaugeText(v, LINES, 99, 2, false), "Room air 60.0 °C, not rising.");
  assert.match(gaugeText(v, LINES, 3, 2, true), /reaches 27 °C in 15 s/);
});

test("names differ by register and withRoom starts from the backend's defaults", () => {
  assert.notEqual(onUpsName("fans", true), onUpsName("fans", false));
  assert.equal(lowerFirst(onUpsName("none", false)), "nothing on the UPS");
  assert.deepEqual(withRoom(null, {}), ROOM_DEFAULTS);
  assert.equal(withRoom(undefined, { onUps: "fans" }).onUps, "fans");
  assert.equal(withRoom({ ...ROOM_DEFAULTS, loopWaterM3: 1 }, { restartAfterS: null }).loopWaterM3, 1);
});
