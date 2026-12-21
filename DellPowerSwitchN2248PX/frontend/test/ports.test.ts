// DCI-382: the port-square and budget-bar helpers behind ClosetView. Run
// with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  barLabel,
  barSegments,
  cages,
  describePorts,
  feedLabel,
  fmtW,
  portRuns,
  supplyLive,
} from "../src/ports.ts";
import type { PortState } from "../src/types.ts";

test("watts read the way the trace labels them", () => {
  assert.equal(fmtW(624), "624 W");
  assert.equal(fmtW(1274), "1,274 W");
  assert.equal(fmtW(2096.5), "2,096.5 W");
  assert.equal(fmtW(0), "0 W");
});

test("24 port squares fit inside each half without overlap", () => {
  for (const [x, first] of [[6.5, 1], [45.5, 25]] as const) {
    const cs = cages(x, 33.5, 37, 13, first);
    assert.equal(cs.length, 24);
    assert.deepEqual(cs.map((c) => c.port), Array.from({ length: 24 }, (_, i) => first + i));
    for (const c of cs) {
      assert.ok(c.x >= x && c.x + c.w <= x + 37, `port ${c.port} is outside the block sideways`);
      assert.ok(c.y >= 33.5 + 3.2 && c.y + c.h <= 33.5 + 13, `port ${c.port} runs into the label or the edge`);
    }
    for (let i = 0; i < cs.length; i++)
      for (let j = i + 1; j < cs.length; j++) {
        const a = cs[i];
        const b = cs[j];
        const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
        assert.ok(apart, `ports ${a.port} and ${b.port} overlap`);
      }
  }
});

test("odd ports are the top row and even ports the bottom row", () => {
  const cs = cages(0, 0, 37, 13, 1);
  assert.ok(cs[0].y < cs[1].y);
  assert.equal(cs[0].x, cs[1].x);
  assert.ok(cs[2].x > cs[0].x);
  assert.equal(cs[0].y, cs[2].y);
});

test("the bar is drawn against the ports' own sum", () => {
  const one = barSegments(624, 600, 1380, 2160);
  assert.ok(Math.abs(one.budget - 624 / 2160) < 1e-12);
  assert.ok(Math.abs(one.reserved - 600 / 2160) < 1e-12);
  assert.ok(Math.abs(one.demand - 1380 / 2160) < 1e-12);
  assert.equal(one.short, true);
  const full = barSegments(2160, 2160, 2160, 2160);
  assert.deepEqual(full, { budget: 1, reserved: 1, demand: 1, short: false });
});

test("the bar never draws reserved past the budget or anything past the scale", () => {
  const s = barSegments(624, 700, 5000, 2160);
  assert.ok(s.reserved <= s.budget);
  assert.equal(s.demand, 1);
  assert.deepEqual(barSegments(0, 0, 0, 0), { budget: 0, reserved: 0, demand: 0, short: false });
});

test("the bar's label says what is reserved, or that the switch is off", () => {
  assert.equal(barLabel(true, 1274, 1260), "1,260 W reserved of 1,274 W");
  assert.equal(barLabel(false, 0, 0), "Switch off: no budget");
});

test("the feed label names the volts and Dell's line", () => {
  assert.equal(feedLabel(120, "low"), "120 V · 100 to 120 V line");
  assert.equal(feedLabel(240, "high"), "240 V · 200 to 240 V line");
});

test("supply 2 is live only when two supplies are installed and the switch is on", () => {
  assert.equal(supplyLive(1, 1, true), true);
  assert.equal(supplyLive(2, 1, true), false);
  assert.equal(supplyLive(2, 2, true), true);
  assert.equal(supplyLive(1, 1, false), false);
});

test("port runs collapse consecutive numbers", () => {
  assert.equal(portRuns([24, 23, 22, 48]), "22 to 24, 48");
  assert.equal(portRuns([5]), "5");
  assert.equal(portRuns([]), "");
});

test("the screen-reader sentence counts every state and gives the watts", () => {
  const states: PortState[] = Array.from({ length: 48 }, (_, i) =>
    i < 24 ? "shed" : i < 45 ? "powered" : "shed",
  );
  const text = describePorts(states, 1274, 1260, 2160);
  assert.match(text, /21 powered \(ports 25 to 45\)/);
  assert.match(text, /27 turned off on this step \(ports 1 to 24, 46 to 48\)/);
  assert.match(text, /Budget 1,274 W, reserved 1,260 W, asked for 2,160 W\./);
  const dark = describePorts(Array.from({ length: 48 }, () => "empty" as PortState), 0, 0, 0);
  assert.match(dark, /48 with nothing plugged in/);
});
