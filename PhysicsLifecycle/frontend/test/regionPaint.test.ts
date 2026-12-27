// DCI-091: what each block of the map shows. The telecom personality must
// paint exactly as it did before the ledger was drawn; the circular one stops
// calling four blocks loads. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LEDGER_PANEL, circularPaint, inkFor, loadColor, loadPaint } from "../src/regionPaint.ts";
import type { MapRegion } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/ledger.json", import.meta.url), "utf8"),
) as {
  regions: MapRegion[];
  telecom: { tD: number; ewasteKg: number; regionLoad: Record<string, number> }[];
  serviceable: { lastRegionLoad: Record<string, number> };
  sealed: { lastRegionLoad: Record<string, number> };
};

test("telecom: every block on every step is the load painting it always was", () => {
  assert.equal(FX.regions.length, 10);
  assert.ok(FX.telecom.length > 100);
  let dark = 0;
  for (const s of FX.telecom) {
    for (const r of FX.regions) {
      // The pre-DCI-091 view, written out: fill from the load, a percent on
      // blocks at least 20 x 7, SATURATED only above 100.
      const load = s.regionLoad[r.id] ?? 0;
      const fill = loadColor(load);
      assert.deepEqual(loadPaint(r, s), {
        fill,
        ink: inkFor(fill),
        over: load > 100,
        label: load > 100 ? `${r.label} — SATURATED` : r.label,
        figure: r.w >= 20 && r.h >= 7 ? `${load.toFixed(0)}%` : null,
      });
    }
    if (s.regionLoad.sites > 0) dark += 1;
  }
  // The run really moves the map: the heatwave takes sites down.
  assert.ok(dark > 0);
  assert.equal(loadPaint(FX.regions[0], null).figure, null);
});

const region = (id: string) => FX.regions.find((r) => r.id === id)!;
const at = (load: Record<string, number>, ewasteKg: number) => ({ regionLoad: load, ewasteKg });

test("circular: the ledger block is a panel, never a load and never SATURATED", () => {
  for (const run of [FX.serviceable, FX.sealed]) {
    const p = circularPaint(region("ledger"), at(run.lastRegionLoad, 0), 0.35);
    assert.deepEqual(p, {
      fill: LEDGER_PANEL, ink: "#ffffff", over: false, label: "Carbon ledger (closes)", figure: null,
    });
  }
  // The engine still sends the clamped figure; the drawing no longer shows it.
  assert.equal(FX.sealed.lastRegionLoad.ledger, 100);
  assert.equal(loadPaint(region("ledger"), at(FX.sealed.lastRegionLoad, 0)).figure, "100%");
});

test("circular: grid reads in kgCO2e/kWh and materials in kg, with no percent", () => {
  const load = FX.sealed.lastRegionLoad;
  const grid = circularPaint(region("grid"), at(load, 5.4), 0.35);
  assert.equal(grid.figure, "0.35 kgCO2e/kWh");
  assert.equal(grid.fill, loadColor(load.grid));
  assert.equal(circularPaint(region("grid"), at(load, 5.4), null).figure, null);
  assert.equal(circularPaint(region("materials"), at(load, 5.4), 0.35).figure, "5.4 kg e-waste");
  assert.equal(circularPaint(region("device"), at(load, 5.4), 0.35).figure, null);
  for (const r of FX.regions) {
    const p = circularPaint(r, at(load, 5.4), 0.35);
    if (["ledger", "grid", "materials", "device"].includes(r.id)) {
      assert.ok(!(p.figure ?? "").includes("%"), r.id);
    } else {
      assert.deepEqual(p, loadPaint(r, at(load, 5.4)), r.id);
    }
  }
});
