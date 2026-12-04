import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  MIN_BAND_PX,
  bandPath,
  layoutLedger,
  ledgerTotal,
  maxLedgerTotal,
  resolveLedger,
  spreadLabels,
} from "../src/components/ledgerflow/layout.ts";
import type { LedgerFlowSpec, LedgerLayout } from "../src/components/ledgerflow/layout.ts";

const FIXTURES = join(dirname(fileURLToPath(import.meta.url)), "fixtures");
const SCALE_PX = 150;

function assertBalanced(layout: LedgerLayout, where: string) {
  const left = layout.bands.reduce((s, b) => s + b.width, 0);
  assert.ok(Math.abs(layout.leftWidth - layout.rightWidth) < 1e-6, `${where}: left ${layout.leftWidth}, right ${layout.rightWidth}`);
  assert.ok(Math.abs(layout.leftWidth - left) < 1e-6, `${where}: node heights are not the band widths`);
  for (const b of layout.bands) assert.ok(b.width >= MIN_BAND_PX - 1e-9, `${where}: a band under the minimum`);
}

// The real ledgers: each fixture is written by that twin's backend test
// (tests/test_viz.py), which fails if the file no longer matches the trace.
const fixtures = readdirSync(FIXTURES).filter((f) => f.startsWith("ledger-") && f.endsWith(".json"));

test("there is a fixture for each pilot twin", () => {
  assert.ok(fixtures.length >= 5, `found ${fixtures.length}`);
});

for (const file of fixtures) {
  const { ledgers, trace } = JSON.parse(readFileSync(join(FIXTURES, file), "utf8")) as {
    ledgers: LedgerFlowSpec[];
    trace: object[];
  };
  for (const spec of ledgers) {
    test(`${file} ${spec.id}: the sum of band widths on each side is equal on every step`, () => {
      const max = maxLedgerTotal(spec, trace);
      assert.ok(max > 0);
      const pxPerUnit = SCALE_PX / max;
      trace.forEach((_, step) => {
        const r = resolveLedger(spec, trace, step);
        const main = layoutLedger(r.rows, pxPerUnit, { totals: r.totals });
        assertBalanced(main, `${spec.id} step ${step}`);
        assertBalanced(layoutLedger(r.cfRows, pxPerUnit, { totals: r.cfTotals }), `${spec.id} counterfactual step ${step}`);
        // Each node's own total from the trace is what its bands carry.
        const tolerance = Number.isInteger(max) ? 0 : 1e-6 * max;
        for (const node of [...main.sources, ...main.sinks]) {
          if (node.declared !== undefined && node.value > 0)
            assert.ok(Math.abs(node.declared - node.value) <= tolerance, `${spec.id} step ${step}: ${node.name} declares ${node.declared}, bands carry ${node.value}`);
        }
      });
    });
  }
}

test("a band under 2 px is drawn at 2 px and flagged, and the sides still balance", () => {
  const rows = [
    { from: "grid", to: "silicon", value: 1_000_000 },
    { from: "grid", to: "cable loss", value: 900 },
    { from: "grid", to: "conversion loss", value: 60_000 },
  ];
  const layout = layoutLedger(rows, SCALE_PX / ledgerTotal(rows));
  const small = layout.bands.find((b) => b.to === "cable loss")!;
  assert.ok(small.scaled < MIN_BAND_PX);
  assert.equal(small.width, MIN_BAND_PX);
  assert.equal(small.enlarged, true);
  assert.equal(layout.sinks.find((n) => n.name === "cable loss")!.enlarged, true);
  assert.equal(layout.bands.find((b) => b.to === "silicon")!.enlarged, false);
  assertBalanced(layout, "minimum band");
});

test("a zero row draws nothing, and the counterfactual shares the scale", () => {
  const spec: LedgerFlowSpec = {
    id: "t", title: "t", unit: "W",
    rows: [{ from: "a", to: "x", field: "x" }, { from: "a", to: "y", values: [0, 5] }],
    counterfactualRows: [{ from: "a", to: "x", values: [20, 40] }],
  };
  const trace = [{ x: 10 }, { x: 15 }];
  assert.equal(maxLedgerTotal(spec, trace), 40);
  const r = resolveLedger(spec, trace, 0);
  const layout = layoutLedger(r.rows, 1);
  assert.equal(layout.bands.length, 1);
  assert.equal(layout.bands[0].width, 10);
  assert.equal(layoutLedger(r.cfRows, 1).bands[0].width, 20);
});

test("a band is the same thickness at both ends, and labels do not collide", () => {
  const layout = layoutLedger([{ from: "a", to: "x", value: 30 }, { from: "b", to: "x", value: 10 }], 1);
  const d = bandPath(layout.bands[1], 0, 100);
  const ys = [...d.matchAll(/,(-?[\d.]+)/g)].map((m) => Number(m[1]));
  assert.ok(ys.includes(layout.bands[1].y0) && ys.includes(layout.bands[1].y0 + 10));
  assert.ok(ys.includes(layout.bands[1].y1) && ys.includes(layout.bands[1].y1 + 10));
  assert.deepEqual(spreadLabels([5, 6, 7, 60], 15), [5, 20, 35, 60]);
});
