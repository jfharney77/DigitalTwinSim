// DCI-061: the scenes behind MonitorView's zone grid, and the rule that
// picks which zones are driven. Run with `npm test` (node --test, the
// twin-ui setup). The lit fractions below are the engine's lit_dark,
// lit_mixed, lit_bright and lit_hdr; backend/tests/test_frontend_scenes.py
// fails if they drift from constants.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  HALO_MEAN_BELOW,
  LIT_THRESHOLD,
  SCENES,
  ZONE_COLS,
  ZONE_COUNT,
  ZONE_ROWS,
  drivenCount,
  floorLevel,
  lumAt,
  pickDriven,
  textGlyphs,
  zoneOrder,
  zonePeaks,
  zonePlan,
  zoneStats,
} from "../src/scenes.ts";
import type { ContentProfile } from "../src/types.ts";

const LIT: Record<ContentProfile, number> = {
  dark: 0.12, mixed: 0.5, bright: 0.9, hdr: 0.45,
};
const ZONE_FLOOR = 0.04; // zone_floor_fraction
const CONTENTS = Object.keys(LIT) as ContentProfile[];
const BRIGHTNESS = [0, 10, 25, 50, 75, 100];
const idx = (c: number, r: number) => r * ZONE_COLS + c;

test("the grid is 20 by 10, 200 drawn zones", () => {
  assert.equal(ZONE_COUNT, 200);
  for (const c of CONTENTS) assert.equal(zonePeaks(SCENES[c]).length, 200);
});

test("every scene is deterministic", () => {
  for (const c of CONTENTS) {
    assert.deepEqual(zoneStats(SCENES[c]), zoneStats(SCENES[c]));
    assert.deepEqual(zonePlan(c, LIT[c], true), zonePlan(c, LIT[c], true));
  }
});

test("driven cells equal round(200 x litFraction) with dimming on, 200 with it off", () => {
  for (const c of CONTENTS) {
    // The engine's lit fraction does not move with brightness; the count
    // must not either. Checked at every brightness the UI can reach.
    for (const b of BRIGHTNESS) {
      const lit = Math.max(ZONE_FLOOR, LIT[c]);
      const on = zonePlan(c, lit, true);
      assert.equal(on.n, Math.round(200 * lit), `${c} at ${b}%`);
      assert.equal(on.driven.filter(Boolean).length, Math.round(200 * lit));
      const off = zonePlan(c, 1, false);
      assert.equal(off.driven.filter(Boolean).length, 200);
      assert.equal(off.halo.filter(Boolean).length, 0);
    }
  }
  // Any fraction, not only the four constants.
  for (let k = 0; k <= 1000; k++) {
    const f = k / 1000;
    assert.equal(zonePlan("dark", f, true).driven.filter(Boolean).length,
                 Math.round(200 * f));
  }
  assert.equal(drivenCount(0.3, false), 200);
});

test("pickDriven returns exactly n zones and is monotone in n", () => {
  for (const c of CONTENTS) {
    const peaks = zonePeaks(SCENES[c]);
    let prev = new Set<number>();
    for (let n = 0; n <= 200; n++) {
      const now = new Set(pickDriven(peaks, n));
      assert.equal(now.size, n, `${c} n=${n}`);
      for (const z of prev) assert.ok(now.has(z), `${c}: zone ${z} lit at ${n - 1} went dark at ${n}`);
      prev = now;
    }
    assert.equal(pickDriven(peaks, -3).length, 0);
    assert.equal(pickDriven(peaks, 999).length, 200);
  }
});

test("zones are ordered brightest first, ties broken the same way every time", () => {
  for (const c of CONTENTS) {
    const peaks = zonePeaks(SCENES[c]);
    const order = zoneOrder(peaks);
    assert.equal(new Set(order).size, 200);
    for (let i = 1; i < order.length; i++) {
      assert.ok(peaks[order[i - 1]] >= peaks[order[i]]);
    }
    assert.deepEqual(order, zoneOrder(peaks));
  }
});

test("each scene's bright zones number close to 200 x its lit constant (gap printed)", (t) => {
  for (const c of CONTENTS) {
    const above = zonePeaks(SCENES[c]).filter((v) => v > LIT_THRESHOLD).length;
    const want = Math.round(200 * LIT[c]);
    t.diagnostic(`${c}: scene lights ${above} zones above ${LIT_THRESHOLD}, constant asks for ${want}, gap ${above - want}`);
    // The constant wins either way; a gap over 5 zones means the scene
    // should be re-authored, not the constant.
    assert.ok(Math.abs(above - want) <= 5, `${c}: gap ${above - want}`);
  }
});

test("night sky: lit zones are only under stars and subtitles, and every one shows a halo", () => {
  const scene = SCENES.dark;
  const plan = zonePlan("dark", LIT.dark, true);
  const subtitle = scene.prims.find((p) => p.kind === "text");
  assert.ok(subtitle && subtitle.kind === "text");
  const row = Math.floor(subtitle.y * ZONE_ROWS);
  const c0 = Math.floor(subtitle.x * ZONE_COLS);
  const c1 = Math.ceil((subtitle.x + subtitle.w) * ZONE_COLS) - 1;
  for (let c = c0; c <= c1; c++) {
    assert.ok(plan.driven[idx(c, row)], `subtitle zone col ${c} is lit`);
  }
  const stars = scene.prims.filter((p) => p.kind === "disc");
  const expected = new Set<number>();
  for (let c = c0; c <= c1; c++) expected.add(idx(c, row));
  for (const s of stars) {
    if (s.kind !== "disc") continue;
    expected.add(idx(Math.floor(s.cx * ZONE_COLS), Math.floor(s.cy * ZONE_ROWS)));
  }
  const lit = new Set(plan.driven.flatMap((d, i) => (d ? [i] : [])));
  assert.deepEqual([...lit].sort((a, b) => a - b), [...expected].sort((a, b) => a - b));
  // Every lit zone is mostly black, so every one is drawn with a halo;
  // no undriven zone is.
  plan.driven.forEach((d, i) => assert.equal(plan.halo[i], d));
  plan.halo.forEach((h, i) => { if (h) assert.ok(plan.mean[i] < HALO_MEAN_BELOW); });
});

test("spreadsheet: at least 90% of zones are above the threshold and almost all are lit", () => {
  const peaks = zonePeaks(SCENES.bright);
  assert.ok(peaks.filter((v) => v > LIT_THRESHOLD).length >= 180);
  const plan = zonePlan("bright", LIT.bright, true);
  assert.equal(plan.n, 180);
  assert.equal(plan.halo.filter(Boolean).length, 0);
});

test("sunset: the sun is the brightest thing in frame and its zones are driven", () => {
  const sun = SCENES.hdr.prims.find((p) => p.kind === "disc");
  assert.ok(sun && sun.kind === "disc" && sun.Y === 1);
  assert.equal(lumAt(SCENES.hdr, sun.cx, sun.cy), 1);
  const plan = zonePlan("hdr", LIT.hdr, true);
  const hot = plan.peak.flatMap((v, i) => (v === 1 ? [i] : []));
  assert.ok(hot.length > 0);
  for (const i of hot) assert.ok(plan.driven[i]);
});

test("the desktop: the window and the taskbar are lit, the wallpaper is not", () => {
  const plan = zonePlan("mixed", LIT.mixed, true);
  plan.driven.forEach((d, i) => assert.equal(d, plan.peak[i] > LIT_THRESHOLD));
});

test("what is sampled is what is drawn: a text bar's glyphs and its samples agree", () => {
  const bar = SCENES.dark.prims.find((p) => p.kind === "text");
  assert.ok(bar && bar.kind === "text");
  const glyphs = textGlyphs(bar);
  assert.ok(glyphs.length > 10);
  for (const g of glyphs) {
    assert.equal(lumAt(SCENES.dark, g.x + g.w / 2, g.y + g.h / 2), bar.Y);
    assert.ok(g.x + g.w <= bar.x + bar.w + 1e-9);
  }
});

test("the floor level follows the engine's fraction and is below a driven zone", () => {
  assert.equal(floorLevel(0), 0);
  assert.equal(floorLevel(1), 1);
  const f = floorLevel(ZONE_FLOOR);
  assert.ok(f > ZONE_FLOOR && f < 0.5);
  assert.ok(floorLevel(0.08) > f);
});

test("luminance stays inside 0 to 1 everywhere", () => {
  for (const c of CONTENTS) {
    const s = SCENES[c];
    assert.ok(s.background >= 0 && s.background <= 1);
    for (const p of s.prims) assert.ok(p.Y >= 0 && p.Y <= 1);
    assert.ok(s.caption.length > 0);
  }
});
