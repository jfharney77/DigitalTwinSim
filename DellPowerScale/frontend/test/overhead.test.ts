// DCI-394: the counters' and gauge band's helpers, on the engine's own
// figures. Run with `npm test` (node --test). The fixture is saved from the
// backend and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  fecShare,
  fmtTb,
  ledgerRow,
  layoutText,
  scenarioFromHash,
  scenarioHash,
  staleNote,
  stepFromHash,
  usableText,
} from "../src/overhead.ts";
import type { OverheadResponse } from "../src/types.ts";

const overhead = JSON.parse(
  readFileSync(new URL("./fixtures/overhead.json", import.meta.url), "utf8"),
) as OverheadResponse;
const phases = ["off", "form", "stripe", "serve", "fill", "addnode", "rebalance", "served"].map(
  (phase) => ({ phase }),
);

test("the hash names a scenario, a step or a phase", () => {
  assert.equal(scenarioFromHash(""), "expand");
  assert.equal(scenarioFromHash("#step=5"), "expand");
  assert.equal(scenarioFromHash("#scenario=reprotect"), "reprotect");
  assert.equal(scenarioFromHash("#scenario=reprotect&step=7"), "reprotect");
  assert.equal(stepFromHash("#step=7", phases), 7);
  assert.equal(stepFromHash("#step=99", phases), 7);
  assert.equal(stepFromHash("#scenario=reprotect&step=6", phases), 6);
  assert.equal(stepFromHash("#phase=addnode", phases), 5);
  assert.equal(stepFromHash("#scenario=reprotect&phase=served", phases), 7);
  assert.equal(stepFromHash("#phase=nope", phases), null);
  assert.equal(stepFromHash("#anatomy", phases), null);
  assert.equal(stepFromHash("#step=3", []), null);
  assert.equal(scenarioHash("expand"), "");
  assert.equal(scenarioHash("reprotect"), "#scenario=reprotect");
});

test("no row before the cluster forms or for an unknown scenario", () => {
  assert.equal(ledgerRow(null, "expand", 4), null);
  assert.equal(ledgerRow(overhead, "expand", 0), null);
  assert.equal(ledgerRow(overhead, "nope", 4), null);
  assert.equal(ledgerRow(overhead, "expand", 99), null);
});

test("usable capacity follows the layout", () => {
  assert.equal(usableText(ledgerRow(overhead, "expand", 4)), "300 TB (6 + 2)");
  assert.equal(usableText(ledgerRow(overhead, "expand", 5)), "500 TB (10 + 2)");
  assert.equal(layoutText(ledgerRow(overhead, "reprotect", 7)), "10 + 2");
  assert.equal(usableText(null), "—");
});

test("the protection share of what is on disk", () => {
  // 6 + 2: a quarter. An empty cluster states its layout's share.
  assert.equal(fecShare(ledgerRow(overhead, "expand", 4)), 0.25);
  assert.equal(fecShare(ledgerRow(overhead, "expand", 1)), 0.25);
  // Old files stay 6 + 2 after the join.
  assert.equal(fecShare(ledgerRow(overhead, "expand", 5)), 0.25);
  // Rewritten at 10 + 2: a sixth.
  assert.ok(Math.abs(fecShare(ledgerRow(overhead, "reprotect", 7)) - 1 / 6) < 1e-6);
  assert.equal(fecShare(null), 0);
});

test("files at the earlier layout are named until they are rewritten", () => {
  assert.equal(staleNote(ledgerRow(overhead, "expand", 4)), null);
  assert.equal(
    staleNote(ledgerRow(overhead, "expand", 5)),
    "243 TB of files still at the earlier layout, so the cluster holds 473 TB as laid out",
  );
  assert.equal(
    staleNote(ledgerRow(overhead, "reprotect", 6)),
    "121.5 TB of files still at the earlier layout, so the cluster holds 486.5 TB as laid out",
  );
  assert.equal(staleNote(ledgerRow(overhead, "reprotect", 7)), null);
});

test("terabytes print without a trailing zero", () => {
  assert.equal(fmtTb(291.6), "291.6");
  assert.equal(fmtTb(324), "324");
  assert.equal(fmtTb(307.84), "307.8");
});
