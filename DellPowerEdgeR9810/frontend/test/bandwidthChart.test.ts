// DCI-385: the bandwidth panel's geometry and wording, on the figures
// backend/tests/test_bandwidth.py pins.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  bar,
  describe,
  gbs,
  load,
  percent,
  polyline,
  saturationSentence,
  scale,
} from "../src/bandwidthChart.ts";

const r9810 = {
  id: "r9810", label: "R9810, one socket", status: "announced", sockets: 1,
  channels: 16, mts: 12800, cores: 192, peakGbs: 1638.4, perCoreGbs: 8.53,
  sustainedGbs: 1310.7, utilisation: 0.3125, loadedLatencyNs: 121.4,
  allCoresDemandGbs: 491.52, allCoresUtilisation: 0.375, allCoresLatencyNs: 125,
} as const;
const r770 = {
  ...r9810, id: "r770", label: "R770, two sockets", status: "shipping",
  sockets: 2, mts: 6400, cores: 172, peakGbs: 819.2, perCoreGbs: 4.76,
  sustainedGbs: 655.4, utilisation: 0.625, loadedLatencyNs: 151.7,
} as const;
const curve = [0, 30, 60, 90].map((p, i) => ({
  utilisationPercent: p,
  latencyNs: [110, 120.7, 147.5, 335][i],
}));

test("bars share one scale, so the R770's is half as long", () => {
  const a = bar(r9810, 409.6, 1638.4, 400);
  const b = bar(r770, 409.6, 1638.4, 400);
  assert.equal(a.peak, 400);
  assert.equal(b.peak, 200);
  assert.equal(a.demand, b.demand);
  assert.equal(a.demand, 100);
  assert.ok(a.demand < a.sustained && a.sustained < a.peak);
  assert.equal(a.over, false);
});

test("no workload draws no demand, and too much stops at the ceiling", () => {
  assert.equal(bar(r9810, 0, 1638.4, 400).demand, 0);
  const over = bar(r770, 900, 1638.4, 400);
  assert.equal(over.over, true);
  assert.equal(over.demand, over.sustained);
});

test("the latency scale brackets the curve and rises to the right", () => {
  const s = scale(curve, { left: 50, right: 450, top: 10, bottom: 210 });
  assert.deepEqual(s.yTicks, [100, 150, 200, 250, 300, 350]);
  assert.deepEqual(s.xTicks, [0, 15, 30, 45, 60, 75, 90]);
  assert.equal(s.x(0), 50);
  assert.equal(s.x(90), 450);
  assert.ok(s.y(121.4) > s.y(151.7));
  const ys = polyline(curve, s).split(" ").map((p) => Number(p.split(",")[1]));
  for (let i = 1; i < ys.length; i++) assert.ok(ys[i] < ys[i - 1]);
});

test("figures read as the page prints them", () => {
  assert.equal(gbs(1638.4), "1,638.4 GB/s");
  assert.equal(gbs(0), "0.0 GB/s");
  assert.equal(percent(0.3125), "31%");
  assert.equal(percent(0.625), "63%");
});

test("the saturation sentence follows the flag", () => {
  const s = {
    targetPercent: 90, demandGbs: 1179.6, threadsNeeded: 461, cores: 192,
    reachable: false, accessesPerCoreMToTarget: 96, accessesPerCoreMToCeiling: 106.7,
    rateMultiple: 2.4,
  };
  const no = saturationSentence(s, 40);
  assert.match(no, /461 threads at 40 M/);
  assert.match(no, /192 cores/);
  assert.match(no, /2\.4 times/);
  const yes = saturationSentence({ ...s, threadsNeeded: 150, reachable: true }, 40);
  assert.match(yes, /can run that many/);
  assert.doesNotMatch(yes, /no thread count/);
});

test("the description changes when the workload starts", () => {
  assert.match(describe([r9810, r770], 0, 80), /no workload traffic at this step/);
  const on = describe([r9810, r770], 409.6, 80);
  assert.match(on, /R9810, one socket: peak 1,638\.4 GB\/s, 8\.53 GB\/s a core/);
  assert.match(on, /31% of the estimated/);
  assert.match(on, /R770, two sockets: peak 819\.2 GB\/s, 4\.76 GB\/s a core/);
  assert.match(on, /63% of the estimated/);
  assert.equal(load(r770, 409.6, 80), 0.625);
  assert.equal(load(r9810, 0, 80), 0);
});
