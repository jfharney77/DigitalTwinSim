import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  boostFactor,
  deskLife,
  formatMah,
  formatMinutes,
  formatMonths,
  formatPct,
  formatUa,
  formatWhen,
  joinBoxes,
  keyboardWeek,
  levelBox,
  months,
  mouseWeek,
} from "../src/life.ts";

// The backend's own answers, saved by backend/tests/test_frontend_fixture.py:
// the served figures block and a grid of desks with the months load.py gives.
const fixture = JSON.parse(
  readFileSync(new URL("./lifeFixture.json", import.meta.url), "utf8"),
);
const f = fixture.figures;
const close = (a: number, b: number, tol = 1e-9) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

test("every desk in the backend's grid gives the backend's months", () => {
  assert.ok(fixture.desks.length >= 40);
  for (const d of fixture.desks) {
    const life = deskLife(f, d);
    close(life.kbMonths, d.kbMonths, 1e-9);
    close(life.mouseMonths, d.mouseMonths, 1e-9);
    close(life.keystrokeShare, d.keystrokeShare, 1e-12);
  }
});

test("the default desk is the trace's: 37.2 and 34.8 months", () => {
  const d = { awakeH: f.awakeH, keystrokes: f.keystrokes, moveH: f.moveH, activeDays: f.activeDays };
  const life = deskLife(f, d);
  close(life.kbMonths, f.kbMonths);
  close(life.mouseMonths, f.mouseMonths);
  assert.equal(life.kbMonths.toFixed(1), "37.2");
  assert.equal(life.mouseMonths.toFixed(1), "34.8");
  close(life.keystrokeShare, f.keystrokeShareOfBattery, 1e-12);
  assert.equal(life.kbMeetsClaim, true);
  assert.equal(life.mouseMeetsClaim, false);
  assert.equal(life.first, "mouse");
});

test("the catalog item's table: 36.3, 27.5, 50.6, 21.5 and 12.1 months", () => {
  const base = { awakeH: 8, keystrokes: 10000, moveH: 0.5, activeDays: 5 };
  assert.equal(deskLife(f, { ...base, keystrokes: 20000 }).kbMonths.toFixed(1), "36.3");
  assert.equal(deskLife(f, { ...base, activeDays: 7 }).kbMonths.toFixed(1), "27.5");
  assert.equal(deskLife(f, { ...base, moveH: 0.25 }).mouseMonths.toFixed(1), "50.6");
  assert.equal(deskLife(f, { ...base, moveH: 1 }).mouseMonths.toFixed(1), "21.5");
  assert.equal(deskLife(f, { ...base, moveH: 2 }).mouseMonths.toFixed(1), "12.1");
});

test("the keyboard's week is awake, asleep and keystrokes", () => {
  const w = keyboardWeek(f, { awakeH: 8, keystrokes: 10000, moveH: 0.5, activeDays: 5 });
  close(w.awake, 6.0);
  close(w.asleep, 0.64);
  close(w.keystrokes, 1 / 6);
  close(w.total, w.awake + w.asleep + w.keystrokes);
});

test("the mouse's cell gives up 2.35 mAh for each one its rail delivers", () => {
  close(boostFactor(f), 3 / (1.5 * 0.85));
  const w = mouseWeek(f, { awakeH: 8, keystrokes: 0, moveH: 0.5, activeDays: 5 });
  close(w.boostLoss, (w.moving + w.idle + w.asleep) * (1 / 0.85 - 1));
  close(w.total, boostFactor(f) * (5 * (0.5 * 1.8 + 7.5 * 0.05 + 16 * 0.005) + 2 * 24 * 0.005));
});

test("movement is capped by the hours awake", () => {
  const capped = deskLife(f, { awakeH: 1, keystrokes: 0, moveH: 4, activeDays: 5 });
  const exact = deskLife(f, { awakeH: 1, keystrokes: 0, moveH: 1, activeDays: 5 });
  close(capped.mouseMonths, exact.mouseMonths);
});

test("more hours awake never lengthens either life", () => {
  let kb = Infinity;
  let mouse = Infinity;
  for (let h = 1; h <= 24; h += 0.5) {
    const life = deskLife(f, { awakeH: h, keystrokes: 10000, moveH: 0.5, activeDays: 5 });
    assert.ok(life.kbMonths < kb && life.mouseMonths < mouse, `at ${h} h`);
    kb = life.kbMonths;
    mouse = life.mouseMonths;
  }
});

test("which runs out first, and the tie", () => {
  const base = { awakeH: 8, keystrokes: 10000, activeDays: 5 };
  assert.equal(deskLife(f, { ...base, moveH: 0.25 }).first, "keyboard");
  assert.equal(deskLife(f, { ...base, moveH: 2 }).first, "mouse");
  assert.equal(deskLife(f, { ...base, moveH: fixture.crossMoveH }).first, "together");
});

test("months guards a zero draw", () => {
  assert.equal(months(1100, 0, 30.44), Infinity);
  assert.equal(formatMonths(Infinity), "no draw");
});

test("a cell's level rises from the bottom of its box and never leaves it", () => {
  const cell = { x: 4, y: 10, w: 14, h: 12 };
  assert.deepEqual(levelBox(100, cell), { x: 4.5, y: 10.5, w: 13, h: 11 });
  assert.deepEqual(levelBox(0, cell), { x: 4.5, y: 21.5, w: 13, h: 0 });
  close(levelBox(50, cell).h, 5.5);
  close(levelBox(50, cell).y, 16);
  assert.deepEqual(levelBox(140, cell), levelBox(100, cell));
  assert.deepEqual(levelBox(-5, cell), levelBox(0, cell));
});

test("side-by-side boxes join edge to edge at a shared height", () => {
  const a = { x: 4, y: 5, w: 14, h: 16 };
  const b = { x: 24, y: 5, w: 16, h: 16 };
  assert.deepEqual(joinBoxes(a, b), { x1: 18, y1: 13, x2: 24, y2: 13 });
  assert.deepEqual(joinBoxes(b, a), { x1: 24, y1: 13, x2: 18, y2: 13 });
});

test("stacked boxes join facing edges at the middle of their overlap", () => {
  const a = { x: 10, y: 0, w: 10, h: 5 };
  const b = { x: 14, y: 10, w: 10, h: 5 };
  assert.deepEqual(joinBoxes(a, b), { x1: 17, y1: 5, x2: 17, y2: 10 });
});

test("figures are written the way the page shows them", () => {
  assert.equal(formatMah(0), "0 mAh");
  assert.equal(formatMah(-0.0000001), "0 mAh");
  assert.equal(formatMah(0.033333), "0.033 mAh");
  assert.equal(formatMah(1.2), "1.20 mAh");
  assert.equal(formatMah(1100), "1,100 mAh");
  assert.equal(formatMonths(37.16), "37.2 months");
  assert.equal(formatMonths(200), "over 10 years");
  assert.equal(formatPct(100), "100%");
  assert.equal(formatPct(99.887879), "99.89%");
  assert.equal(formatPct(99.999766), "over 99.99%");
  assert.equal(formatPct(67.7), "68%");
  assert.equal(formatPct(6.28), "6.3%");
  assert.equal(formatPct(0), "0%");
  assert.equal(formatUa(41.82), "41.8 µA");
  assert.equal(formatUa(154.2), "154 µA");
  assert.equal(formatMinutes(30), "30 minutes");
  assert.equal(formatMinutes(60), "1 hour");
  assert.equal(formatMinutes(90), "1 h 30 min");
  assert.equal(formatMinutes(240), "4 hours");
});

test("the trace's clock reads in the unit of each step", () => {
  assert.equal(formatWhen(0, 30.44), "day 0");
  assert.equal(formatWhen(1 / 1440, 30.44), "1 min");
  assert.equal(formatWhen(8 / 24, 30.44), "8 hours");
  assert.equal(formatWhen(1, 30.44), "day 1");
  assert.equal(formatWhen(7, 30.44), "day 7");
  assert.equal(formatWhen(12 * 30.44, 30.44), "month 12");
  assert.equal(formatWhen(34.83 * 30.44, 30.44), "month 34.8");
});
