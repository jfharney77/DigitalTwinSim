// DCI-051 acceptance checks for the pure band helper, on engine output.
// fixtures.json holds SimState rows the backend engine produced on
// 2026-12-05: the encrypted-source guided scenario on days 29 and 35, 50 TB
// at entropy 100 on day 5, and the thirty-fulls dataset preset on days 1, 2
// and 40 (regionLoad dropped). The ledger fields they come from are
// digest-pinned in backend/tests/test_engine.py, so they cannot drift.
// Run: npm test (Node 22.6+ strips the TypeScript types).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { MIN_W, W_MAX, fmtFactor, streamBands } from "../src/streamBands.ts";

const fx = JSON.parse(readFileSync(new URL("./fixtures.json", import.meta.url), "utf8"));

test("quiet estate: past Boost the band is under a tenth of the stream from day 2", () => {
  const [, day2, day40] = fx.quiet;
  for (const s of [day2, day40]) {
    const b = streamBands(s, 50);
    assert.equal(b.logical.width, W_MAX);
    // The bytes are under a tenth. The drawn band is held at the spec's
    // 0.4-unit floor (exactly a tenth of 4) and carries the not-to-scale flag.
    assert.ok(b.unique.tb < b.logical.tb / 10, `${b.unique.tb}`);
    assert.ok(b.unique.width <= b.logical.width / 10 + 1e-12, `${b.unique.width}`);
    assert.ok(b.unique.notToScale);
    assert.ok(!b.dedupeWarn && !b.compressionWarn);
  }
});

test("first full: nothing deduped, so the dedupe label warns and compression does not", () => {
  const b = streamBands(fx.quiet[0], 50);
  assert.equal(b.unique.width, b.logical.width);
  assert.ok(b.dedupeWarn && !b.compressionWarn);
});

test("host encryption: three equal bands and both labels warn at x1.0", () => {
  const [before, after] = fx.encrypted;
  const a = streamBands(after, 100);
  assert.equal(a.logical.width, a.unique.width);
  assert.equal(a.unique.width, a.novel.width);
  assert.ok(a.dedupeWarn && a.compressionWarn);
  assert.equal(fmtFactor(a.dedupe), "×1.0");
  assert.equal(fmtFactor(a.compression), "×1.0");
  const b = streamBands(before, 100);
  assert.ok(!b.dedupeWarn && !b.compressionWarn);
});

test("high entropy without encryption: only the compression label warns", () => {
  const b = streamBands(fx.entropy100[0], 50);
  assert.ok(!b.dedupeWarn);
  assert.ok(b.compressionWarn);
});

test("a band too thin to see is drawn at the minimum and flagged", () => {
  const b = streamBands(fx.quiet[1], 50);
  assert.equal(b.novel.width, MIN_W);
  assert.ok(b.novel.notToScale);
  assert.ok(b.novel.tb > 0);
  // Nothing at all draws nothing.
  assert.equal(streamBands(null, 50).logical.width, 0);
});

test("bands never widen downstream", () => {
  for (const rows of Object.values(fx)) {
    for (const s of rows) {
      const b = streamBands(s, 100);
      assert.ok(b.novel.tb <= b.unique.tb + 1e-9 && b.unique.tb <= b.logical.tb + 1e-9);
    }
  }
});
