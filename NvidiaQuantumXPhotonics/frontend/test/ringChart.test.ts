// DCI-238: the "why liquid" panel's drawing helpers. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { DB_MAX, SHARE_MAX, dbY, kelvinX, lossPath, shareText, shareWidth } from "../src/ringChart.ts";

const BOX = { x: 50, y: 10, w: 320, h: 140 };

test("a bar is as long as its share, and never missing", () => {
  assert.equal(shareWidth(300, 1), 300 / SHARE_MAX);
  assert.equal(shareWidth(300, 99), 300);
  assert.ok(shareWidth(300, 0.0001) > 1);
});

test("small shares keep a decimal", () => {
  assert.equal(shareText(0.0071), "0.7% of its limit");
  assert.equal(shareText(1.407), "141% of its limit");
});

test("the axes meet at no drift and no loss", () => {
  assert.equal(kelvinX(BOX, 0), 210);
  assert.equal(dbY(BOX, DB_MAX), 10);
  assert.equal(dbY(BOX, -1), 150);
});

test("a curve starts at the top edge and leaves out flipped points", () => {
  const pts = [
    { kelvin: -2, heated: null, unheated: null },
    { kelvin: -1, heated: 8, unheated: null },
    { kelvin: 0, heated: 0, unheated: 0 },
    { kelvin: 1, heated: 4, unheated: 12 },
  ];
  const heated = lossPath(BOX, pts, "heated");
  // From the top edge, a quarter of the way along -1 to 0.
  assert.ok(heated.startsWith(`M${kelvinX(BOX, -0.75).toFixed(1)} 10.0L`));
  assert.ok(lossPath(BOX, pts, "unheated").endsWith(`${kelvinX(BOX, 0.5).toFixed(1)} 10.0`));
  assert.equal(lossPath(BOX, pts.slice(0, 1), "heated"), "");
});
