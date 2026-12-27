// DCI-076: the arithmetic behind ChassisView's fan-bill ribbons and the PSU
// efficiency sparkline. Run with `npm test` (node --test). The ticks and the
// geometry are saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  HAIRLINE_BELOW,
  LABEL_AT_LEAST,
  curveAt,
  liveRuns,
  ribbonLayout,
  sparkline,
} from "../src/ribbons.ts";

const fx = JSON.parse(readFileSync(new URL("./fixtures/fan_bill.json", import.meta.url), "utf8"));
const bays = fx.bays as { x: number; w: number }[];
const allFans = (fx.fans as { x: number; w: number }[]).map((f) => ({ ...f, alive: true }));
const wallWidth = allFans[8].x + allFans[8].w - allFans[0].x;
const near = (a: number, b: number, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} is not ${b}`);
const widthOf = (rs: ReturnType<typeof ribbonLayout>) => rs.reduce((a, r) => a + r.width, 0);
const pieceWidth = (rs: ReturnType<typeof ribbonLayout>) =>
  rs.reduce((a, r) => a + r.pieces.reduce((b, p) => b + (p.x1 - p.x0), 0), 0);

test("the ribbons' widths sum to the wall width whenever there are fan watts", () => {
  for (const tick of [fx.oneLoud, fx.lastTick]) {
    for (const bill of [tick.sledFanBillW, tick.sledFanBillByPowerW]) {
      const rs = ribbonLayout(bill, tick.fanPowerW, bays, allFans);
      assert.equal(rs.length, 8);
      near(widthOf(rs), wallWidth);
      near(pieceWidth(rs), wallWidth);
      // Side by side in slot order: each starts where the one before ends.
      let x = allFans[0].x;
      for (const r of rs) {
        assert.equal(r.pieces.length, 1);
        near(r.pieces[0].x0, x);
        x = r.pieces[0].x1;
      }
      near(x, allFans[0].x + wallWidth);
    }
  }
});

test("at the bay end a ribbon is as wide as its bay", () => {
  const rs = ribbonLayout(fx.lastTick.sledFanBillW, fx.lastTick.fanPowerW, bays, allFans);
  for (const r of rs) {
    near(r.pieces[0].bx0, bays[r.slot].x);
    near(r.pieces[0].bx1, bays[r.slot].x + bays[r.slot].w);
  }
});

test("an empty bay gets no ribbon, and the rest still cover the wall", () => {
  const withGaps = bays.map((b, i) => (i === 2 || i === 5 ? null : b));
  const rs = ribbonLayout(fx.lastTick.sledFanBillByPowerW, fx.lastTick.fanPowerW, withGaps, allFans);
  assert.deepEqual(rs.map((r) => r.slot), [0, 1, 3, 4, 6, 7]);
  near(widthOf(rs), wallWidth);
});

test("the fan-bill scenario's last tick: 49.6 % each by need, 22.2 % each by power", () => {
  const t = fx.lastTick;
  const need = ribbonLayout(t.sledFanBillW, t.fanPowerW, bays, allFans);
  assert.equal(need[0].share.toFixed(3), "0.496");
  assert.equal(need[1].share.toFixed(3), "0.496");
  assert.equal(need[0].watts.toFixed(0), "157");
  assert.deepEqual(need.map((r) => r.top), [true, true, false, false, false, false, false, false]);
  assert.deepEqual(need.map((r) => r.labelled), [true, true, false, false, false, false, false, false]);
  // 0.41 W of 315.7 W is about an eighth of a unit: a hairline, still drawn.
  for (const r of need.slice(2)) {
    assert.ok(r.width > 0 && r.width < HAIRLINE_BELOW && r.hairline);
    assert.equal(r.watts.toFixed(2), "0.41");
  }
  const power = ribbonLayout(t.sledFanBillByPowerW, t.fanPowerW, bays, allFans);
  assert.equal(power[0].share.toFixed(3), "0.222");
  assert.equal(power[1].share.toFixed(3), "0.222");
  for (const r of power.slice(2)) {
    assert.equal(r.share.toFixed(3), "0.093");
    assert.ok(r.width >= LABEL_AT_LEAST && r.labelled && !r.hairline && !r.top);
  }
});

test("zero fan watts gives no ribbons", () => {
  assert.deepEqual(ribbonLayout(fx.lastTick.sledFanBillW, 0, bays, allFans), []);
  assert.deepEqual(ribbonLayout([0, 0, 0, 0, 0, 0, 0, 0], 315.7, bays, allFans), []);
  assert.deepEqual(ribbonLayout(fx.lastTick.sledFanBillW, 315.7, bays, allFans.map((f) => ({ ...f, alive: false }))), []);
});

test("a dead fan takes no ribbon: the ribbons cover the live fans exactly once", () => {
  const t = fx.fanKilled;
  const fans = allFans.map((f, i) => ({ ...f, alive: i !== fx.killedFan }));
  const runs = liveRuns(fans);
  assert.equal(runs.length, 2);
  const live = runs.reduce((a, [x0, x1]) => a + (x1 - x0), 0);
  const dead = allFans[fx.killedFan];
  for (const bill of [t.sledFanBillW, t.sledFanBillByPowerW]) {
    const rs = ribbonLayout(bill, t.fanPowerW, bays, fans);
    near(widthOf(rs), live);
    near(pieceWidth(rs), live);
    const pieces = rs.flatMap((r) => r.pieces).sort((a, b) => a.x0 - b.x0);
    for (let i = 0; i < pieces.length; i++) {
      // No piece lies on the dead fan, and no two pieces overlap.
      assert.ok(pieces[i].x1 <= dead.x + 1e-9 || pieces[i].x0 >= dead.x + dead.w - 1e-9);
      if (i > 0) assert.ok(pieces[i].x0 >= pieces[i - 1].x1 - 1e-9);
    }
  }
  // By need the first loud sled's ribbon ends inside the left run and the second straddles the dead fan.
  const need = ribbonLayout(t.sledFanBillW, t.fanPowerW, bays, fans);
  assert.equal(need[1].pieces.length, 2);
  // The two pieces share the bay's bottom edge between them.
  near(need[1].pieces[0].bx1, need[1].pieces[1].bx0);
});

test("the two largest payers are marked only when they pay more than the rest", () => {
  const equal = ribbonLayout([10, 10, 10, 10, 10, 10, 10, 10], 80, bays, allFans);
  assert.ok(equal.every((r) => !r.top));
  const one = ribbonLayout(fx.oneLoud.sledFanBillW, fx.oneLoud.fanPowerW, bays, allFans);
  assert.deepEqual(one.filter((r) => r.top).map((r) => r.slot), [0]);
});

test("the sparkline's dot sits at the tick's PSU load, on the curve", () => {
  const curve = fx.psuEfficiencyCurve as [number, number][];
  const box = { x: 10, y: 5, w: 40, h: 4 };
  const s = sparkline(curve, fx.lastTick.psuLoadPct, box);
  assert.ok(s.dot);
  near(s.dot!.x, box.x + (box.w * fx.lastTick.psuLoadPct) / 100);
  // The engine's own efficiency at this load is the curve read at this load.
  near(curveAt(curve, fx.lastTick.psuLoadPct / 100), fx.lastTick.psuEfficiency, 5e-4);
  assert.ok(s.dot!.y > box.y && s.dot!.y < box.y + box.h);
  assert.equal(s.points.split(" ").length, curve.length);
  assert.equal(sparkline(curve, null, box).dot, null);
  assert.equal(sparkline([], 18, box).points, "");
  // Past either end the dot stays in the box.
  near(sparkline(curve, 140, box).dot!.x, box.x + box.w);
});
