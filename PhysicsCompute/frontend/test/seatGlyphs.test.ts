// DCI-096: each seat's air and headroom, checked without a DOM. Run with
// `npm test` (node --test). The frames are saved from the engine's
// `positional` guided scenario and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  NOTCH_MIN,
  PREHEAT_BAND,
  PREHEAT_SPAN_C,
  chainCaption,
  limitLines,
  preheatPerSeatC,
  rampY,
  seatChain,
  seatGlyphs,
} from "../src/seatGlyphs.ts";
import type { SeatGlyph } from "../src/seatGlyphs.ts";
import type { SimState, SystemMap } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/positional.json", import.meta.url), "utf8"),
) as {
  maps: Record<string, SystemMap>;
  frames: Record<string, SimState>;
  idleFrame: SimState;
  darkFrame: SimState;
  fourGpuFrame: SimState;
  xe9680Frame: SimState;
  xe9712Frame: SimState;
};

const MAP = FX.maps.xe7745;
const at = (t: number): SeatGlyph[] => seatGlyphs(FX.frames[String(t)], MAP.regions);
const near = (a: number, b: number, eps = 1e-9) =>
  assert.ok(Math.abs(a - b) <= eps, `${a} is not ${b}`);
const labels = (gs: SeatGlyph[]) => gs.map((g) => g.headroomLabel);

test("eight seats in engine order, each on its own region", () => {
  const gs = at(300);
  assert.deepEqual(gs.map((g) => g.seat), [1, 2, 3, 4, 5, 6, 7, 8]);
  assert.deepEqual(gs.map((g) => g.regionId), [0, 1, 2, 3, 4, 5, 6, 7].map((p) => `gpu-${p}`));
  for (const g of gs) {
    const r = MAP.regions.find((x) => x.id === g.regionId)!;
    assert.deepEqual(g.box, { x: r.x, y: r.y, w: r.w, h: r.h });
  }
});

test("t = 300, settled: the staircase climbs 1.1 °C a seat and six seats show their headroom", () => {
  const gs = at(300);
  gs.forEach((g, p) => {
    near(g.inletC, 30 + 1.1 * p);
    near(g.preheatC, 1.1 * p);
    assert.equal(g.limitC, 90);
  });
  assert.deepEqual(
    gs.map((g) => g.preheatLabel),
    ["+0.0°", "+1.1°", "+2.2°", "+3.3°", "+4.4°", "+5.5°", "+6.6°", "+7.7°"],
  );
  assert.deepEqual(labels(gs), [
    "6.0° left", "4.9° left", "3.8° left", "2.7° left", "1.6° left", "0.5° left",
    "−2% clock", "−4% clock",
  ]);
  assert.deepEqual(gs.map((g) => g.clamped), [false, false, false, false, false, false, true, true]);
  assert.deepEqual(gs.map((g) => g.clockLostPct), [0, 0, 0, 0, 0, 0, 2, 4]);
});

test("t = 300: the card that paints hottest is not one of the two that are paying", () => {
  const frame = FX.frames["300"];
  const gs = at(300);
  const hottest = gs.reduce((a, b) => (frame.regionTemps[b.regionId] > frame.regionTemps[a.regionId] ? b : a));
  assert.equal(hottest.seat, 6);
  assert.equal(hottest.notch, null);
  assert.equal(hottest.headroomLabel, "0.5° left");
  assert.deepEqual(gs.filter((g) => g.notch).map((g) => g.seat), [7, 8]);
  // The clamped seats have cooled below seat 6, which is why colour misleads.
  assert.ok(gs[6].dieC < hottest.dieC && gs[7].dieC < hottest.dieC);
});

test("t = 18, first throttle: seat 8 is over the line and its clock has not dropped yet", () => {
  const gs = at(18);
  assert.deepEqual(labels(gs), [
    "4.5° left", "3.8° left", "3.1° left", "2.4° left", "1.7° left", "1.1° left",
    "0.4° left", "0.3° over",
  ]);
  assert.ok(gs.every((g) => g.notch === null));
  assert.ok(gs[7].tickY < gs[7].limitY, "a die over the line draws its tick above it");
  assert.equal(gs[7].aria, "breathes 37.7 °C air, 0.3 °C above the throttle line");
});

test("t = 26, second throttle: seat 8 is clamped, seat 7 sits on the line", () => {
  const gs = at(26);
  assert.deepEqual(gs.map((g) => g.clamped), [false, false, false, false, false, false, false, true]);
  assert.equal(gs[7].headroomLabel, "−9% clock");
  assert.equal(gs[6].headroomLabel, "0.0° left");
  near(gs[6].headroomC, -0.02);
});

test("t = 60, transition: both downstream seats are clamped by the same 4%", () => {
  const gs = at(60);
  assert.deepEqual(labels(gs).slice(6), ["−4% clock", "−4% clock"]);
  assert.deepEqual(labels(gs).slice(0, 6), [
    "5.8° left", "4.8° left", "3.7° left", "2.7° left", "1.6° left", "0.6° left",
  ]);
});

test("geometry: the preheat column, the tick and the limit line sit on their scales", () => {
  for (const t of [18, 26, 60, 300]) {
    for (const g of at(t)) {
      const { box, preheatBar: bar } = g;
      near(bar.h, (g.preheatC / PREHEAT_SPAN_C) * PREHEAT_BAND * box.h);
      near(bar.y + bar.h, box.y + box.h);
      assert.ok(bar.x >= box.x && bar.x + bar.w <= box.x + box.w);
      near(g.tickY, rampY(box, g.dieC));
      near(g.limitY, rampY(box, 90));
      // 90 °C is five sixths of the way up a 15 to 105 °C ramp.
      near(g.limitY, box.y + box.h / 6);
      // Headroom is the distance from the tick up to the line, in ramp units.
      near(g.tickY - g.limitY, (g.headroomC / 90) * box.h);
      assert.ok(g.rise, "a loaded card is warmer than its air");
      near(g.rise!.y1, bar.y);
      near(g.rise!.y2, g.tickY);
      near(g.riseC, g.dieC - g.inletC);
    }
  }
  // The staircase: each column is taller than the one before by the same step.
  const hs = at(300).map((g) => g.preheatBar.h);
  for (let p = 1; p < hs.length; p++) near(hs[p] - hs[p - 1], 0.11 * PREHEAT_BAND * 20);
});

test("the notch is cut from the top right corner, as deep as the clock lost", () => {
  const gs = at(300);
  for (const g of [gs[6], gs[7]]) {
    const n = g.notch!;
    near(n.y, g.box.y);
    near(n.x + n.w, g.box.x + g.box.w);
    near(n.h, Math.max(NOTCH_MIN, (1 - g.clock) * g.box.h));
  }
  assert.ok(gs[7].notch!.h > gs[6].notch!.h);
  // A clamp of a few tenths of a percent is still a visible cut.
  const frame: SimState = {
    ...FX.frames["300"],
    clockByPosition: [1, 1, 1, 1, 1, 1, 0.997, 0.1],
  };
  const edge = seatGlyphs(frame, MAP.regions);
  assert.equal(edge[6].notch!.h, NOTCH_MIN);
  assert.equal(edge[6].headroomLabel, "−0.3% clock");
  assert.equal(edge[7].notch!.h, edge[7].box.h / 2);
  assert.equal(edge[7].headroomLabel, "−90% clock");
});

test("accessible names say the air and the headroom, or the clock", () => {
  const gs = at(300);
  assert.equal(gs[4].aria, "breathes 34.4 °C air, 1.6 °C below the throttle line");
  assert.equal(gs[0].aria, "breathes 30.0 °C air, 6.0 °C below the throttle line");
  assert.equal(gs[6].aria, "breathes 36.6 °C air, is throttled to 98% clock");
  assert.equal(gs[7].aria, "breathes 37.7 °C air, is throttled to 96% clock");
});

test("one limit line per row of cards, at the same height across the row", () => {
  const gs = at(300);
  const lines = limitLines(gs);
  assert.equal(lines.length, 2);
  for (const l of lines) {
    const row = gs.filter((g) => g.limitY === l.y);
    assert.equal(row.length, 4);
    assert.ok(l.x1 < Math.min(...row.map((g) => g.box.x)));
    assert.ok(l.x2 > Math.max(...row.map((g) => g.box.x + g.box.w)));
    assert.equal(l.limitC, 90);
  }
});

test("the chain follows the engine's order: three steps, a wrap to the second row, three steps", () => {
  const gs = at(300);
  const chain = seatChain(gs);
  assert.deepEqual(chain.map((c) => [c.from, c.to]), [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 7]]);
  assert.deepEqual(chain.map((c) => c.kind), ["step", "step", "step", "wrap", "step", "step", "step"]);
  for (const c of chain.filter((x) => x.kind === "step")) {
    const [x] = c.points[0];
    assert.ok(x > gs[c.from].box.x + gs[c.from].box.w && x < gs[c.to].box.x, "a chevron sits in the gap");
  }
  const wrap = chain[3].points;
  near(wrap[0][1], gs[3].box.y + gs[3].box.h);
  near(wrap[wrap.length - 1][1], gs[4].box.y);
  assert.ok(wrap[1][1] > gs[3].box.y + gs[3].box.h && wrap[1][1] < gs[4].box.y, "the wrap runs between the rows");
});

test("the caption states the per-seat step from the trace and calls it an estimate", () => {
  const gs = at(300);
  assert.equal(preheatPerSeatC(gs), 1.1);
  assert.equal(chainCaption(gs), "+1.1 °C air per seat in this order (model estimate)");
  assert.equal(chainCaption([]), "");
});

test("an idle card: a short rise and a lot of headroom", () => {
  const gs = seatGlyphs(FX.idleFrame, MAP.regions);
  assert.equal(gs.length, 8);
  for (const g of gs) {
    assert.equal(g.notch, null);
    assert.ok(g.headroomC > 30);
    assert.match(g.headroomLabel, /^\d+\.\d° left$/);
    assert.ok(g.tickY > g.limitY);
  }
});

test("a four-GPU build draws four seats and leaves the empty slots alone", () => {
  const gs = seatGlyphs(FX.fourGpuFrame, MAP.regions);
  assert.deepEqual(gs.map((g) => g.seat), [1, 2, 3, 4]);
  assert.deepEqual(seatChain(gs).map((c) => c.kind), ["step", "step", "step"]);
  assert.equal(limitLines(gs).length, 1);
});

test("nothing is drawn with no state, a dark server, or a frame from before the fields existed", () => {
  assert.deepEqual(seatGlyphs(null, MAP.regions), []);
  assert.deepEqual(seatGlyphs(FX.darkFrame, MAP.regions), []);
  const old = { ...FX.frames["300"] } as Partial<SimState>;
  delete old.seatInletC;
  delete old.seatHeadroomC;
  assert.deepEqual(seatGlyphs(old as SimState, MAP.regions), []);
});

test("the XE9680 and the XE9712 rack get no seat glyphs", () => {
  assert.deepEqual(seatGlyphs(FX.xe9680Frame, FX.maps.xe9680.regions), []);
  assert.deepEqual(seatGlyphs(FX.xe9712Frame, FX.maps.xe9712.regions), []);
  assert.deepEqual(limitLines([]), []);
  assert.deepEqual(seatChain([]), []);
});
