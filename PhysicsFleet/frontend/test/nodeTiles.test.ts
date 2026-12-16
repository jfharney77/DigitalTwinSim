// DCI-066: the arithmetic behind the Nodes band's tiles, stripes, dots and
// exposure bracket. Run with `npm test` (node --test, the twin-ui setup). The
// traces are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  EXPOSURE_LABEL,
  MAX_TILES,
  ORDER_CAPTION,
  exposureText,
  nodeTiles,
  perTileLabel,
  tileGrid,
  type TileInput,
} from "../src/nodeTiles.ts";

const fixture: { fields: string[]; traces: Record<string, (number | boolean)[][]> } = JSON.parse(
  readFileSync(new URL("./fixtures/traces.json", import.meta.url), "utf8"),
);

function toState(row: (number | boolean)[]): TileInput {
  const o: Record<string, number | boolean> = {};
  fixture.fields.forEach((f, i) => (o[f] = row[i]));
  return o as unknown as TileInput;
}

const base: TileInput = {
  nodesTotal: 8, nodesHealthy: 8, versionCurrentPct: 100, driftCount: 0,
  updating: false, exposure: false, exposureDaysCum: 0,
};

test("a 3-node VxRail cluster with one node down", () => {
  const t = nodeTiles({ ...base, nodesTotal: 3, nodesHealthy: 2, exposure: true, exposureDaysCum: 2 });
  assert.equal(t.perTile, 1);
  assert.deepEqual(t.tiles.map((x) => x.healthy), [false, true, true]);
  assert.deepEqual(t.tiles.map((x) => x.onNewRelease), [true, true, true]);
  assert.deepEqual(t.exposure, { days: 2 });
  assert.equal(exposureText(2), `${EXPOSURE_LABEL} · 2 exposure days so far`);
  assert.equal(exposureText(1), `${EXPOSURE_LABEL} · 1 exposure day so far`);
});

test("48 nodes at 50% currency: 24 striped, the 25th being updated", () => {
  const t = nodeTiles({ ...base, nodesTotal: 48, nodesHealthy: 48, versionCurrentPct: 50, updating: true });
  assert.equal(t.tiles.length, 48);
  assert.equal(t.perTile, 1);
  assert.equal(t.striped, 24);
  assert.deepEqual(t.tiles.map((x) => x.onNewRelease), [...Array(24).fill(true), ...Array(24).fill(false)]);
  assert.deepEqual(t.tiles.flatMap((x, i) => (x.updating ? [i] : [])), [24]);
  assert.equal(t.exposure, null);
  // The same wave with nothing in progress outlines no tile.
  const idle = nodeTiles({ ...base, nodesTotal: 48, nodesHealthy: 48, versionCurrentPct: 50 });
  assert.equal(idle.tiles.filter((x) => x.updating).length, 0);
});

test("failed tiles come first, the wave follows them", () => {
  const t = nodeTiles({ ...base, nodesTotal: 10, nodesHealthy: 8, versionCurrentPct: 30, updating: true });
  assert.deepEqual(t.tiles.map((x) => x.healthy), [false, false, ...Array(8).fill(true)]);
  assert.deepEqual(t.tiles.flatMap((x, i) => (x.onNewRelease ? [i] : [])), [2, 3, 4]);
  assert.deepEqual(t.tiles.flatMap((x, i) => (x.updating ? [i] : [])), [5]);
});

test("a full wave over failed tiles keeps its count, and nothing is being updated", () => {
  const t = nodeTiles({ ...base, nodesTotal: 4, nodesHealthy: 3, versionCurrentPct: 100, updating: true });
  assert.equal(t.tiles.filter((x) => x.onNewRelease).length, 4);
  assert.equal(t.tiles.filter((x) => x.updating).length, 0);
  // 75% of 4 with one failed: the three stripes sit on the healthy tiles.
  const part = nodeTiles({ ...base, nodesTotal: 4, nodesHealthy: 3, versionCurrentPct: 75, updating: true });
  assert.deepEqual(part.tiles.map((x) => x.onNewRelease), [false, true, true, true]);
  assert.deepEqual(part.tiles.map((x) => x.updating), [true, false, false, false]);
});

test("500 stores are bucketed: 46 tiles of 11 nodes", () => {
  const t = nodeTiles({ ...base, nodesTotal: 500, nodesHealthy: 499, versionCurrentPct: 16 });
  assert.equal(t.perTile, 11);
  assert.equal(t.tiles.length, 46);
  assert.ok(t.tiles.length <= MAX_TILES);
  assert.ok((t.tiles.length - 1) * t.perTile < 500 && t.tiles.length * t.perTile >= 500);
  assert.equal(t.failed, 1); // one failed store marks the tile that holds it
  assert.equal(t.striped, Math.round(0.16 * 46));
  assert.equal(perTileLabel(t.perTile), "1 tile = 11 nodes");
  assert.equal(perTileLabel(1), "1 tile = 1 node");
  // 12 failed stores need two tiles; none failed needs none.
  assert.equal(nodeTiles({ ...base, nodesTotal: 500, nodesHealthy: 488 }).failed, 2);
  assert.equal(nodeTiles({ ...base, nodesTotal: 500, nodesHealthy: 500 }).failed, 0);
});

test("drift above the tile count dots every tile and the last carries +k", () => {
  const t = nodeTiles({ ...base, nodesTotal: 8, driftCount: 11 });
  assert.equal(t.dotted, 8);
  assert.equal(t.driftOverflow, 3);
  assert.ok(t.tiles.every((x) => x.drifted));
  assert.deepEqual(t.tiles.map((x) => x.driftOverflow), [0, 0, 0, 0, 0, 0, 0, 3]);
  // Below the tile count the dots fill from the right and nothing overflows.
  const few = nodeTiles({ ...base, nodesTotal: 8, driftCount: 3 });
  assert.deepEqual(few.tiles.map((x) => x.drifted), [false, false, false, false, false, true, true, true]);
  assert.ok(few.tiles.every((x) => x.driftOverflow === 0));
});

test("an empty estate draws no tiles", () => {
  const t = nodeTiles({ ...base, nodesTotal: 0, nodesHealthy: 0 });
  assert.deepEqual(t.tiles, []);
  assert.deepEqual(tileGrid(0, { x: 0, y: 0, w: 10, h: 5 }), []);
});

test("tile counts match the fields on every tick of every preset and scenario", () => {
  let ticks = 0;
  for (const [name, rows] of Object.entries(fixture.traces)) {
    rows.forEach((row, day) => {
      const s = toState(row);
      const t = nodeTiles(s);
      const at = `${name} day ${day}`;
      const perTile = Math.max(1, Math.ceil(s.nodesTotal / 48));
      const n = Math.ceil(s.nodesTotal / perTile);
      assert.equal(t.perTile, perTile, at);
      assert.equal(t.tiles.length, n, at);
      assert.ok(n <= 48, at);
      if (s.nodesTotal <= 48) assert.equal(n, s.nodesTotal, at);
      const down = s.nodesTotal - s.nodesHealthy;
      assert.equal(t.tiles.filter((x) => !x.healthy).length, Math.min(n, Math.ceil(down / perTile)), at);
      if (perTile === 1) assert.equal(t.tiles.filter((x) => !x.healthy).length, down, at);
      assert.equal(
        t.tiles.filter((x) => x.onNewRelease).length,
        Math.round((s.versionCurrentPct / 100) * n), at,
      );
      assert.equal(t.tiles.filter((x) => x.drifted).length, Math.min(s.driftCount, n), at);
      assert.equal(
        t.tiles.reduce((a, x) => a + x.driftOverflow, 0),
        Math.max(0, s.driftCount - n), at,
      );
      // The bracket exists exactly when the tick's exposure flag is set.
      assert.equal(t.exposure !== null, s.exposure, at);
      if (t.exposure) assert.equal(t.exposure.days, s.exposureDaysCum, at);
      // At most one tile is being updated, never a striped one, and only
      // while the engine says an update is in progress.
      const upd = t.tiles.filter((x) => x.updating);
      assert.ok(upd.length <= 1, at);
      assert.ok(upd.every((x) => !x.onNewRelease), at);
      if (!s.updating) assert.equal(upd.length, 0, at);
      ticks++;
    });
  }
  assert.ok(ticks > 2000, `only ${ticks} ticks checked`);
});

test("the grid stays inside its box and no two tiles overlap", () => {
  const box = { x: 3, y: 36, w: 94, h: 6 };
  for (const n of [1, 3, 8, 24, 25, 46, 48]) {
    const g = tileGrid(n, box);
    assert.equal(g.length, n);
    const rows = new Set(g.map((r) => r.y.toFixed(3)));
    assert.equal(rows.size, n > 24 ? 2 : 1, `rows at n=${n}`);
    for (const r of g) {
      assert.ok(r.w > 0 && r.h > 0);
      assert.ok(r.x >= box.x - 1e-9 && r.x + r.w <= box.x + box.w + 1e-9, `x at n=${n}`);
      assert.ok(r.y >= box.y - 1e-9 && r.y + r.h <= box.y + box.h + 1e-9, `y at n=${n}`);
    }
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      const a = g[i], b = g[j];
      const apart = a.x + a.w <= b.x + 1e-9 || b.x + b.w <= a.x + 1e-9 ||
        a.y + a.h <= b.y + 1e-9 || b.y + b.h <= a.y + 1e-9;
      assert.ok(apart, `tiles ${i} and ${j} overlap at n=${n}`);
    }
    // The spec's floor: a tile is at least about 1.8 map units wide.
    assert.ok(g[0].w >= 1.8, `tile width ${g[0].w} at n=${n}`);
  }
});

test("the caption says the order is for reading", () => {
  assert.match(ORDER_CAPTION, /ordered for reading/);
  assert.match(ORDER_CAPTION, /does not track each one/);
});

test("across sites the bracket names the exposed sites and the average days", () => {
  const t = nodeTiles({
    ...base, nodesTotal: 100, nodesHealthy: 99, exposure: true,
    exposureDaysCum: 0.16, sitesDeployed: 50, exposedSites: 1,
  });
  assert.deepEqual(t.exposure, { days: 0.16, exposedSites: 1, sites: 50 });
  assert.equal(
    exposureText(0.16, 1, 50),
    `${EXPOSURE_LABEL} at 1 of 50 sites · 0.16 exposure days per site so far`,
  );
});
