// DCI-336: the layout and wording behind TrustView's byte ticks and digest
// cells. Run with `npm test` (node --test). The counts in the fixtures below
// are the ones backend/tests/test_evidence.py pins.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  BYTES_PER_ROW,
  blockStrips,
  caption,
  describe,
  diffMask,
  digestBox,
  digestCells,
  nibbleOpacity,
  rowsFor,
} from "../src/digestGlyphs.ts";

const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const BLOCKS = [
  { name: "boot-block", size: 64, changed: [] },
  { name: "dxe-core", size: 256, changed: range(48) },
  { name: "setup", size: 128, changed: [] },
  { name: "status-reporter", size: 32, changed: range(6) },
  { name: "update-handler", size: 64, changed: [] },
];
// The bios-image region's inner box on the map.
const RECT = { x: 5.5, y: 40.7, w: 22, h: 17 };

test("one tick per byte, the altered ones marked", () => {
  const strips = blockStrips(BLOCKS, RECT);
  assert.equal(strips.length, 5);
  assert.equal(strips.reduce((n, s) => n + s.ticks.length, 0), 544);
  assert.deepEqual(strips.map((s) => s.changedCount), [0, 48, 0, 6, 0]);
  assert.equal(strips.flatMap((s) => s.ticks).filter((t) => t.changed).length, 54);
  // The attack rewrites a prefix: the first 48 ticks of dxe-core.
  assert.ok(strips[1].ticks.slice(0, 48).every((t) => t.changed));
  assert.ok(strips[1].ticks.slice(48).every((t) => !t.changed));
});

test("a strip's length is its block's size, two rows past 128 bytes", () => {
  const strips = blockStrips(BLOCKS, RECT);
  assert.equal(rowsFor(64), 1);
  assert.equal(rowsFor(128), 1);
  assert.equal(rowsFor(256), 2);
  const width = (i: number) => {
    const row0 = strips[i].ticks.filter((t) => t.y === strips[i].ticks[0].y);
    return row0.reduce((w, t) => w + t.w, 0);
  };
  assert.ok(Math.abs(width(2) - RECT.w) < 1e-9); // 128 bytes fill the row
  assert.ok(Math.abs(width(0) - RECT.w / 2) < 1e-9); // 64 bytes, half
  assert.ok(Math.abs(width(3) - RECT.w / 4) < 1e-9); // 32 bytes, a quarter
  assert.equal(new Set(strips[1].ticks.map((t) => t.y)).size, 2);
  assert.equal(strips[1].ticks[BYTES_PER_ROW].x, strips[1].ticks[0].x);
});

test("the strips stay inside the box and never overlap", () => {
  for (const h of [17, 9, 4]) {
    const rect = { ...RECT, h };
    const strips = blockStrips(BLOCKS, rect);
    let floor = rect.y;
    for (const s of strips) {
      assert.ok(s.labelY > floor - 1e-9, `${s.name} label below the block above`);
      const top = Math.min(...s.ticks.map((t) => t.y));
      const bottom = Math.max(...s.ticks.map((t) => t.y + t.h));
      assert.ok(top >= s.labelY - 1e-9, `${s.name} ticks under its name`);
      for (const t of s.ticks) {
        assert.ok(t.x >= rect.x - 1e-9 && t.x + t.w <= rect.x + rect.w + 1e-9);
      }
      floor = bottom;
    }
    assert.ok(floor <= rect.y + rect.h + 1e-9, `fits a height of ${h}`);
  }
  assert.deepEqual(blockStrips([], RECT), []);
});

test("a digest is 128 square cells in 8 rows of 16, inside its box", () => {
  const full = "0123456789abcdef".repeat(8);
  const rect = { x: 3, y: 20, w: 15.2, h: 7.8 };
  const cells = digestCells(full, rect);
  assert.equal(cells.length, 128);
  assert.equal(new Set(cells.map((c) => c.y)).size, 8);
  assert.equal(new Set(cells.map((c) => c.x)).size, 16);
  assert.deepEqual(cells.slice(0, 16).map((c) => c.value), range(16));
  for (const c of cells) {
    assert.equal(c.w, c.h);
    assert.ok(c.x + c.w <= rect.x + rect.w + 1e-9);
    assert.ok(c.y + c.h <= rect.y + rect.h + 1e-9);
  }
  const box = digestBox(128, rect);
  assert.ok(Math.abs(box.w - 16 * cells[0].w) < 1e-9);
  assert.ok(Math.abs(box.h - 8 * cells[0].h) < 1e-9);
  assert.deepEqual(digestCells("", rect), []);
});

test("sixteen distinct shades, rising with the value", () => {
  const shades = range(16).map(nibbleOpacity);
  assert.equal(new Set(shades).size, 16);
  for (let i = 1; i < 16; i++) assert.ok(shades[i] > shades[i - 1]);
  assert.ok(shades[0] > 0 && shades[15] <= 1);
});

test("the mask lists the characters that differ", () => {
  assert.deepEqual(diffMask("abcd", "abcd"), []);
  assert.deepEqual(diffMask("abcd", "abzd"), [2]);
  assert.deepEqual(diffMask("", "abcd"), []);
  assert.equal(diffMask("0".repeat(128), "1".repeat(128)).length, 128);
});

const COUNTS = {
  imageBytes: 544,
  digestCells: 128,
  digestBits: 512,
  blockChanges: BLOCKS,
};

test("the caption states the avalanche from the backend's counts", () => {
  assert.equal(
    caption({ ...COUNTS, bytesChanged: 54, measuredDigestFull: "d9", digestCellsDiffering: 122, digestBitsDiffering: 260 }),
    "54 of 544 bytes changed (9.9%) · 260 of 512 digest bits differ (50.8%), 122 of 128 characters",
  );
  assert.equal(
    caption({ ...COUNTS, bytesChanged: 0, measuredDigestFull: "", digestCellsDiffering: 0, digestBitsDiffering: 0 }),
    "0 of 544 bytes changed · nothing measured yet",
  );
  assert.equal(
    caption({ ...COUNTS, bytesChanged: 0, measuredDigestFull: "08", digestCellsDiffering: 0, digestBitsDiffering: 0 }),
    "0 of 544 bytes changed · all 128 digest characters match",
  );
  assert.equal(
    caption({ ...COUNTS, bytesChanged: 54, measuredDigestFull: "08", digestCellsDiffering: 0, digestBitsDiffering: 0 }),
    "54 of 544 bytes changed (9.9%) · the last measurement was taken before the change, so its digest still matches",
  );
});

test("the description names every block", () => {
  const text = describe({ ...COUNTS, bytesChanged: 54, measuredDigestFull: "d9", digestCellsDiffering: 122, digestBitsDiffering: 260 });
  assert.match(text, /dxe-core 256 bytes, 48 changed/);
  assert.match(text, /status-reporter 32 bytes, 6 changed/);
  assert.match(text, /260 of 512 digest bits differ/);
});
