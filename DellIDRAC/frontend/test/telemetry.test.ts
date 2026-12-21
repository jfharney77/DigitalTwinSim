// DCI-284: the browser's telemetry arithmetic against the backend's. The
// fixture is kept equal to backend/app/telemetry.py by
// backend/tests/test_telemetry.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { barWidth, budget, fig, percent, seconds } from "../src/telemetry.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/telemetry.json", import.meta.url), "utf8"),
);

const close = (a: number, b: number) =>
  Math.abs(a - b) <= 1e-4 + 1e-6 * Math.abs(b);

test("every interval and fleet size agrees with the backend", () => {
  assert.equal(fx.grid.length, fx.intervals.length * fx.fleets.length);
  for (const { fleet, budget: want } of fx.grid) {
    const got = budget(fx.inputs, fx.floorS, want.intervalS, fleet);
    const where = `${want.intervalS} s, ${fleet} servers`;
    for (const key of Object.keys(want)) {
      if (key === "limits") continue;
      const g = (got as Record<string, unknown>)[key];
      if (typeof want[key] === "number") {
        assert.ok(close(g as number, want[key]), `${key} at ${where}: ${g} != ${want[key]}`);
      } else {
        assert.equal(g, want[key], `${key} at ${where}`);
      }
    }
    assert.deepEqual(got.limits.map((l) => l.id), want.limits.map((l: { id: string }) => l.id), where);
    got.limits.forEach((l, i) => {
      const w = want.limits[i];
      assert.equal(l.binds, w.binds, `${l.id} binds at ${where}`);
      assert.equal(l.name, w.name);
      assert.equal(l.unit, w.unit);
      for (const key of ["used", "capacity", "share", "breaksAtS"] as const) {
        assert.ok(close(l[key], w[key]), `${l.id}.${key} at ${where}: ${l[key]} != ${w[key]}`);
      }
    });
  }
});

test("the spec's table: 0.8 Mb/s a server at 1 s, 3.84% of the uplink", () => {
  const b = budget(fx.inputs, fx.floorS, 1, 1000);
  assert.equal(b.perServerMbps, 0.8);
  assert.equal(b.switchMbps, 38.4);
  assert.equal(b.uplinkShare, 0.0384);
  assert.equal(b.jsonTbPerDay, 8.64);
  assert.equal(b.settable, false);
  assert.equal(b.verdictId, "idrac-minimum");
});

test("the network is the last limit at 1,000 servers", () => {
  for (const interval of fx.intervals) {
    const ids = budget(fx.inputs, fx.floorS, interval, 1000).limits.map((l) => l.id);
    assert.deepEqual(ids, ["idrac-minimum", "storage", "parse", "network"]);
  }
});

test("figures read plainly", () => {
  assert.equal(fig(0.0133), "0.0133");
  assert.equal(fig(38.4), "38.4");
  assert.equal(fig(8640), "8,640");
  assert.equal(fig(4.735), "4.74");
  assert.equal(percent(0.00384), "0.384%");
  assert.equal(percent(10), "1,000%");
  assert.equal(seconds(0.7102), "710 ms");
  assert.equal(seconds(10), "10 s");
  assert.equal(barWidth(0.00384) > 0, true);
  assert.equal(barWidth(3.5), 100);
});
