// DCI-074: wording of the spares table. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { keepText, oneIn, pct, usd } from "../src/sparesFormat.ts";

test("a chance keeps the digits that tell small ones apart", () => {
  assert.equal(pct(0), "0%");
  assert.equal(pct(0.0004), "<0.01%");
  assert.equal(pct(0.37), "0.37%");
  assert.equal(pct(7.3698), "7.37%");
  assert.equal(pct(35.84), "35.8%");
});

test("the spec's dusty row reads one visit in fourteen", () => {
  assert.equal(oneIn(7.37), "about 1 visit in 14");
  assert.equal(oneIn(1.05), "about 1 visit in 95");
  assert.equal(oneIn(0.01), "");
  assert.equal(oneIn(80), "");
});

test("the kit is worded per part", () => {
  assert.equal(keepText(0, "Fan"), "none");
  assert.equal(keepText(1, "Fan"), "1 fan");
  assert.equal(keepText(2, "Fan"), "2 fans");
  assert.equal(keepText(1, "Power supply"), "1 supply");
  assert.equal(keepText(2, "Power supply"), "2 supplies");
  assert.equal(keepText(1, "SSD"), "1 drive");
  assert.equal(keepText(3, "Spinning drive"), "3 drives");
});

test("money", () => {
  assert.equal(usd(5.354), "$5.35");
  assert.equal(usd(600), "$600");
});
