// DCI-285: the browser's upgrade arithmetic against the backend's. The fixture
// is kept equal to backend/app/upgrade.py by backend/tests/test_upgrade.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import {
  bars,
  clusterUpgrade,
  duration,
  hostTurn,
  minutes,
  percent,
  ticks,
  verdictId,
} from "../src/upgrade.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/upgrade.json", import.meta.url), "utf8"),
);
const DEFAULT = { hosts: 4, ram: 512, link: 25, dirty: 0.5, reboot: 15 };

function same(got: unknown, want: unknown, where: string) {
  if (typeof want === "number") {
    const g = got as number;
    assert.ok(Math.abs(g - want) <= 1e-4 + 1e-6 * Math.abs(want), `${where}: ${g} != ${want}`);
  } else if (Array.isArray(want)) {
    assert.equal((got as unknown[]).length, want.length, where);
    want.forEach((w, i) => same((got as unknown[])[i], w, `${where}[${i}]`));
  } else if (want && typeof want === "object") {
    for (const k of Object.keys(want)) {
      same((got as Record<string, unknown>)[k], (want as Record<string, unknown>)[k], `${where}.${k}`);
    }
  } else {
    assert.equal(got, want, where);
  }
}

test("every case agrees with the backend", () => {
  assert.ok(fx.cases.length > 100);
  for (const c of fx.cases) {
    const where = `${c.link} GbE, ${c.ram} GB, ${c.dirty} GB/s, ${c.reboot} min, ${c.hosts} hosts`;
    const turn = hostTurn(fx.inputs, c);
    const cluster = clusterUpgrade(fx.inputs, c.hosts, turn);
    same(turn, c.turn, `turn at ${where}`);
    same(cluster, c.cluster, `cluster at ${where}`);
    assert.equal(verdictId(turn, cluster), c.verdictId, where);
  }
});

test("the default: 21.8 minutes a host, 87.1 for four, the reboot 69% of it", () => {
  const turn = hostTurn(fx.inputs, DEFAULT);
  const cluster = clusterUpgrade(fx.inputs, 4, turn);
  assert.deepEqual(turn.stages.map((s) => s.seconds), [179.2, 900, 60, 48, 120]);
  assert.equal(minutes(turn.totalS!), "21.8 min");
  assert.equal(minutes(cluster.totalS!), "87.1 min");
  assert.equal(percent(cluster.rebootShare!), "69%");
});

test("1.0 GB/s dirtied on 10 GbE never converges", () => {
  const turn = hostTurn(fx.inputs, { ...DEFAULT, link: 10, dirty: 1.0 });
  assert.equal(turn.converges, false);
  assert.equal(turn.totalS, null);
  assert.deepEqual(bars(turn, clusterUpgrade(fx.inputs, 4, turn), 600), []);
});

test("bars: one row a host, end to end, filling the width", () => {
  const turn = hostTurn(fx.inputs, DEFAULT);
  const cluster = clusterUpgrade(fx.inputs, 4, turn);
  const drawn = bars(turn, cluster, 600);
  assert.equal(drawn.length, 20);
  drawn.forEach((b, i) => {
    if (i === 0) return assert.equal(b.x, 0);
    const prev = drawn[i - 1];
    assert.ok(Math.abs(b.x - (prev.x + prev.width)) < 1e-6);
  });
  const last = drawn[drawn.length - 1];
  assert.ok(Math.abs(last.x + last.width - 600) < 1e-6);
  assert.deepEqual([...new Set(drawn.map((b) => b.host))], [1, 2, 3, 4]);
  const widest = drawn.reduce((a, b) => (b.width > a.width ? b : a));
  assert.equal(widest.stage, "reboot");
});

test("ticks and durations read plainly", () => {
  assert.deepEqual(ticks(5228.8), [0, 15, 30, 45, 60, 75]);
  assert.ok(ticks(40000).length <= 7);
  assert.equal(duration(48), "48 s");
  assert.equal(duration(179.2), "3.0 min");
  assert.equal(duration(10246.4), "2.8 h");
});
