// DCI-081: the pipeline row's geometry, checked without a DOM. Run with
// `npm test` (node --test, the twin-ui setup). The frames are saved from the
// engine's find-the-bottleneck scenario and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  EMPTY_PIPE,
  LABEL_BAND,
  PIPE_STAGES,
  arrivalAt,
  pipeLayout,
  pipeScale,
  totalBacklogTb,
} from "../src/pipeLayout.ts";
import type { PipeGeom } from "../src/pipeLayout.ts";
import type { DataMap, SimEvent, SimState, Workload } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/find-the-bottleneck.json", import.meta.url), "utf8"),
) as {
  map: DataMap;
  workload: Workload;
  events: SimEvent[];
  frames: Record<string, SimState>;
  series: SimState[];
  scale: { maxRate: number; pileRef: number };
  consoleFrame: SimState;
};

const HOURS = [60, 119, 120, 130, 150, 155];
const scale = pipeScale(FX.series, [FX.workload.rawArrivalTbh]);
const at = (h: number): PipeGeom =>
  pipeLayout(FX.map, FX.frames[String(h)], scale, arrivalAt(FX.workload, FX.events, h));
const piles = (g: PipeGeom) => Object.fromEntries(g.piles.map((p) => [p.stage, p.tb]));
const region = (id: string) => FX.map.regions.find((r) => r.id === id)!;

test("the scale is the whole trace's, and matches the engine's own maxima", () => {
  assert.deepEqual(scale, FX.scale);
  assert.deepEqual(scale, { maxRate: 36, pileRef: 240 });
});

test("t = 119: one pile, in front of process; process wears the crown", () => {
  const g = at(119);
  assert.deepEqual(piles(g), { process: 240 });
  assert.equal(g.piles[0].label, "240 TB");
  assert.deepEqual(g.crown, { regionId: "process", caption: "sets the pace" });
  assert.equal(g.slowest, undefined);
  assert.equal(g.caption, "240 TB waiting ÷ 6 TB/h = 40.0 h stale");
});

test("t = 120: two piles at once, and the crown has moved to index", () => {
  const g = at(120);
  assert.deepEqual(piles(g), { process: 212, index: 21 });
  assert.deepEqual(g.crown, { regionId: "index", caption: "sets the pace" });
  assert.equal(g.slowest, undefined);
  assert.equal(g.caption, "233 TB waiting ÷ 15 TB/h = 15.5 h stale");
  // The square root keeps the small pile visible beside the large one.
  const [big, small] = g.piles;
  assert.ok(small.h > 3 && small.h < big.h, `${small.h} vs ${big.h}`);
});

test("t = 155: nothing waiting, arrivals set the pace, index is only the slowest", () => {
  const g = at(155);
  assert.deepEqual(g.piles, []);
  assert.deepEqual(g.crown, { regionId: "sources", caption: "arrivals set the pace" });
  assert.deepEqual(g.slowest, { regionId: "index", caption: "slowest, not binding" });
  assert.equal(g.caption, "nothing waiting: data is 0.0 h stale");
  // With arrivals limiting, every connector carries the same thin flow.
  const flows = new Set(g.connectors.map((c) => c.flowThick));
  assert.equal(flows.size, 1);
  assert.ok([...flows][0] > 0);
});

test("the pile moves from process to index and then is gone", () => {
  const seen = HOURS.map((h) => Object.keys(piles(at(h))).join("+") || "none");
  assert.deepEqual(seen, ["process", "process", "process+index", "index", "index", "none"]);
  assert.deepEqual(
    HOURS.map((h) => piles(at(h))),
    [{ process: 122 }, { process: 240 }, { process: 212, index: 21 }, { index: 163 }, { index: 23 }, {}],
  );
});

test("every frame: the caption's three numbers are the frame's, and the quotient is the lag", () => {
  for (const h of HOURS) {
    const s = FX.frames[String(h)];
    const g = at(h);
    const total = totalBacklogTb(s);
    assert.equal(
      total,
      PIPE_STAGES.reduce((a, st) => a + s.stageBacklogsTb[st], 0),
    );
    if (total > 0) {
      assert.equal(Math.round((total / s.throughputTbh) * 10) / 10, s.freshnessLagH, `t=${h}`);
      const m = /^([\d.]+) TB waiting ÷ ([\d.]+) TB\/h = ([\d.]+) h stale$/.exec(g.caption);
      assert.ok(m, g.caption);
      assert.deepEqual(m.slice(1).map(Number), [total, s.throughputTbh, s.freshnessLagH]);
    } else {
      assert.equal(s.freshnessLagH, 0);
      assert.equal(g.caption, "nothing waiting: data is 0.0 h stale");
    }
  }
});

test("every frame: connector thickness is monotone in rate and inside 1 to 10 units", () => {
  for (const h of HOURS) {
    const cs = [...at(h).connectors].sort((a, b) => a.rateTbh - b.rateTbh);
    assert.equal(cs.length, 5);
    for (let i = 1; i < cs.length; i++) {
      assert.ok(cs[i].thick >= cs[i - 1].thick);
      if (cs[i].rateTbh > cs[i - 1].rateTbh) assert.ok(cs[i].thick > cs[i - 1].thick);
    }
    for (const c of cs) {
      assert.ok(c.thick >= 1 && c.thick <= 10, `${c.from} ${c.thick}`);
      assert.ok(c.flowThick <= c.thick);
      assert.equal(c.thick, 1 + (9 * c.rateTbh) / scale.maxRate);
    }
  }
});

test("connector widths change only when a stage rate changes", () => {
  const thicks = (h: number) => Object.fromEntries(at(h).connectors.map((c) => [c.from, c.thick]));
  assert.deepEqual(thicks(60), thicks(119));
  const before = thicks(119);
  const after = thicks(120);
  for (const from of Object.keys(before)) {
    if (from === "process") assert.ok(after[from] > before[from]);
    else assert.equal(after[from], before[from]);
  }
  for (const h of [130, 150, 155]) assert.deepEqual(thicks(h), after);
});

test("flow is drawn only from the limiter onwards, at the throughput's thickness", () => {
  const g = at(119); // process limits at 6 TB/h
  const flow = Object.fromEntries(g.connectors.map((c) => [c.from, c.flowThick]));
  assert.equal(flow.sources, 0);
  assert.equal(flow.ingest, 0);
  assert.equal(flow.process, 1 + (9 * 6) / 36);
  assert.equal(flow.index, flow.process);
  assert.equal(flow.serve, flow.process);
  // process's own connector is full; index's and serve's have room to spare.
  const by = Object.fromEntries(g.connectors.map((c) => [c.from, c]));
  assert.equal(by.process.flowThick, by.process.thick);
  assert.ok(by.index.flowThick < by.index.thick);
});

test("connectors sit in the gaps and piles stay off the upstream label", () => {
  for (const h of HOURS) {
    const g = at(h);
    for (const c of g.connectors) {
      const a = region(c.from);
      const b = region(c.to);
      assert.equal(c.x, a.x + a.w);
      assert.equal(c.x + c.w, b.x);
      assert.equal(c.y + c.thick / 2, a.y + a.h / 2);
    }
    for (const p of g.piles) {
      const r = region(p.stage);
      assert.equal(p.x + p.w, r.x); // against the stage's left edge
      assert.equal(p.y + p.h, r.y + r.h); // standing on the row's floor
      assert.ok(p.y >= r.y + LABEL_BAND - 1e-9, `${p.stage} pile top ${p.y}`);
      assert.ok(p.h > 0);
    }
  }
});

test("the sources connector follows a set-workload event", () => {
  const events: SimEvent[] = [
    { atH: 50, action: "set-workload", workload: { ...FX.workload, rawArrivalTbh: 12 } },
  ];
  assert.equal(arrivalAt(FX.workload, events, 49), 8);
  assert.equal(arrivalAt(FX.workload, events, 50), 12);
  assert.equal(arrivalAt(FX.workload, [], 300), 8);
});

test("no state, no scale or no activity gives an empty geometry, not zero-width pipes", () => {
  assert.equal(pipeLayout(FX.map, null, scale), EMPTY_PIPE);
  assert.equal(pipeLayout(FX.map, FX.frames["119"], { maxRate: 0, pileRef: 0 }), EMPTY_PIPE);
  const quiet: SimState = {
    ...FX.frames["155"],
    throughputTbh: 0,
    stageBacklogsTb: { ingest: 0, process: 0, index: 0, serve: 0 },
  };
  assert.equal(pipeLayout(FX.map, quiet, scale), EMPTY_PIPE);
  const noRow: DataMap = { ...FX.map, regions: FX.map.regions.filter((r) => r.id !== "serve") };
  assert.equal(pipeLayout(noRow, FX.frames["119"], scale), EMPTY_PIPE);
  assert.deepEqual(EMPTY_PIPE, { connectors: [], piles: [], caption: "" });
});
