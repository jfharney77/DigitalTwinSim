// DCI-349: the read-out's wording. Run with `npm test` (node --test). The
// fixture is GET /api/heldline, kept current by backend/tests/test_heldline.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { percent, pickRow, pollingLine, readout, resetLine, seconds } from "../src/heldline.ts";
import type { HeldLineResponse } from "../src/types.ts";

const data = JSON.parse(
  readFileSync(new URL("./fixtures/heldline.json", import.meta.url), "utf8"),
) as HeldLineResponse;

test("a 60-second keep-alive is held behind every preset", () => {
  for (const f of data.firewalls) {
    const row = pickRow(data, 60, f.id)!;
    assert.ok(row.held, f.id);
    assert.match(readout(row), /^Line held: Dell's request arrives at once/);
    assert.equal(resetLine(row, f.resets), null);
  }
  assert.equal(
    readout(pickRow(data, 60, "azure")!),
    "Line held: Dell's request arrives at once (keep-alive 60 s, firewall forgets after 240 s; estimates).",
  );
});

test("the spec's three dead rows read as the table does", () => {
  assert.match(readout(pickRow(data, 300, "azure")!), /^28% of requests land on a dead line and wait up to 93 s, 13 s on average/);
  assert.match(readout(pickRow(data, 900, "azure")!), /^74% .* up to 693 s \(11\.6 min\), 257 s \(4\.3 min\) on average/);
  assert.match(readout(pickRow(data, 900, "aws")!), /^62% .* up to 583 s \(9\.7 min\)/);
  assert.ok(pickRow(data, 300, "aws")!.held);
  assert.ok(pickRow(data, 900, "gcp")!.held);
});

test("every read-out says its figures are estimates", () => {
  for (const row of data.rows) assert.match(readout(row), /estimates\)\.$/);
  assert.match(pollingLine(data), /150 s \(2\.5 min\) on average and up to 300 s \(5\.0 min\).*\(estimate\)\.$/);
});

test("the reset line names who documents it", () => {
  const azure = pickRow(data, 300, "azure")!;
  assert.match(resetLine(azure, true)!, /^This vendor documents a reset.*21% wait, up to 63 s\.$/);
  assert.match(resetLine(azure, false)!, /^If the firewall answers/);
});

test("formatting", () => {
  assert.equal(percent(0), "0%");
  assert.equal(percent(0.004), "1%");
  assert.equal(percent(0.2793), "28%");
  assert.equal(seconds(93), "93 s");
  assert.equal(seconds(3600), "3,600 s (60.0 min)");
  assert.equal(pickRow(data, 61, "azure"), null);
});
