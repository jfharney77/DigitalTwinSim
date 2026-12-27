// DCI-136: the arithmetic and geometry behind LoopView's time ring. Run with
// `npm test` (node --test). The trace is saved from the engine, trimmed to the
// fields the ring reads, and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LABEL_SHARE,
  MAX_LAPS,
  RING_DANGER,
  RING_LABEL,
  RING_PANEL,
  STAGES,
  arcPath,
  arcPoints,
  contrast,
  drawn,
  labelAt,
  lateTally,
  notchLabel,
  queueCaption,
  leaderAt,
  localState,
  overrunUs,
  pathLength,
  pointAt,
  queueArc,
  ringArcs,
  ringCaption,
  ringEnd,
  ringScale,
  ringTrack,
  slackTick,
} from "../src/ringArcs.ts";
import type { LedgerState } from "../src/ringArcs.ts";

type Step = LedgerState & { step: number; phase: string };
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as {
  healthy: Step[];
  pathCollapses: Step[];
  arithmetic: { slackUs: number; localRoundTripUs: number; localLedgerUs: Record<string, number> };
};
const at = (phase: string, trace: Step[] = FX.healthy) => {
  const s = trace.find((x) => x.phase === phase);
  assert.ok(s, `no ${phase} step`);
  return s;
};
const SCALE = ringScale(FX.healthy);
const SLACK = FX.arithmetic.slackUs;
// The anatomy's region bounds (x 3 to 97, y 4 to 54).
const TRACK = ringTrack([{ x: 3, y: 4, w: 94, h: 50 }]);
const near = (a: number, b: number, eps = 1e-9) => assert.ok(Math.abs(a - b) < eps, `${a} vs ${b}`);

test("one lap is the closed round trip at photon, on both traces", () => {
  assert.equal(SCALE, 42_500);
  assert.equal(SCALE, at("photon").roundTripUs);
  assert.equal(ringScale(FX.pathCollapses), 42_500);
  assert.equal(ringScale([at("idle")]), 0);
  assert.deepEqual(ringArcs(at("photon"), 0), []);
});

test("on every step each arc is its stage field and the ring ends at roundTripUs / scale", () => {
  for (const trace of [FX.healthy, FX.pathCollapses]) {
    for (const s of trace) {
      const arcs = ringArcs(s, SCALE);
      assert.equal(arcs.length, STAGES.filter(([f]) => s[f] > 0).length);
      let cursor = 0;
      let us = 0;
      for (const a of arcs) {
        assert.equal(a.us, s[a.stage]);
        assert.equal(a.start, cursor);
        near(a.end - a.start, s[a.stage] / SCALE, 1e-12);
        cursor = a.end;
        us += a.us;
      }
      assert.equal(us, s.roundTripUs);
      assert.equal(cursor, s.roundTripUs / SCALE);
      assert.equal(ringEnd(s, SCALE), s.roundTripUs / SCALE);
    }
  }
});

test("the photon step's arcs are the engine's seven stage times and close the lap", () => {
  const arcs = ringArcs(at("photon"), SCALE);
  assert.deepEqual(arcs.map((a) => a.us), [1_000, 10_000, 7_000, 3_000, 13_500, 3_000, 5_000]);
  assert.deepEqual(
    arcs.map((a) => a.regionId),
    ["controls", "uplink", "gpu", "encoder", "downlink", "app", "display"],
  );
  assert.equal(arcs[arcs.length - 1].end, 1);
  // Closing means the dot is back on the start notch of the first lap.
  const start = pointAt(0, TRACK);
  const end = pointAt(1, TRACK);
  near(end.x, start.x, 1e-6);
  near(end.y, start.y, 1e-6);
});

test("the two network arcs are 55% of the closed lap and longer than render + encode + decode", () => {
  const arcs = ringArcs(at("photon"), SCALE);
  const span = (stages: string[]) =>
    arcs.filter((a) => stages.includes(a.stage)).reduce((n, a) => n + a.us, 0);
  const network = span(["uplinkUs", "downlinkUs"]);
  const compute = span(["renderUs", "encodeUs", "decodeUs"]);
  assert.equal(network, 23_500);
  assert.equal(network, at("photon").networkUs);
  assert.equal(compute, 13_000);
  assert.equal(Math.round((network / SCALE) * 100), 55);
  // And as drawn: the eye's measure agrees with the ledger.
  const len = (stages: string[]) =>
    arcs
      .filter((a) => stages.includes(a.stage))
      .reduce((n, a) => n + pathLength(arcPoints(a.start, a.end, TRACK)), 0);
  assert.ok(len(["uplinkUs", "downlinkUs"]) > len(["renderUs", "encodeUs", "decodeUs"]));
});

test("the ring fills as the click travels", () => {
  assert.deepEqual(ringArcs(at("idle"), SCALE), []);
  assert.deepEqual(ringArcs(at("input"), SCALE).map((a) => a.stage), ["inputUs", "uplinkUs"]);
  const ends = FX.healthy.slice(3, 9).map((s) => ringEnd(s, SCALE));
  for (let i = 1; i < ends.length; i++) assert.ok(ends[i] > ends[i - 1]);
});

test("degrade runs to just past three laps with a 75 ms queue arc at the downlink's end", () => {
  const s = at("degrade");
  assert.equal(s.roundTripUs, 128_583);
  assert.equal(ringEnd(s, SCALE).toFixed(2), "3.03");
  const q = queueArc(s, SCALE);
  assert.ok(q);
  assert.equal(q.us, 75_000);
  const down = ringArcs(s, SCALE).find((a) => a.stage === "downlinkUs")!;
  assert.equal(q.end, down.end);
  near(q.end - q.start, 75_000 / SCALE, 1e-12);
  assert.ok(q.start > down.start);
  // The one-lap fallback form of the same step.
  assert.equal(overrunUs(s, SCALE, 1), 86_083);
  assert.equal(overrunUs(s, SCALE), 0);
});

test("the slack tick is 16 ms into the wait: not passed on steady, passed on degrade", () => {
  assert.equal(SLACK, 16_000);
  const steady = slackTick(at("steady"), SLACK, SCALE)!;
  assert.equal(steady.passed, false);
  assert.equal(queueArc(at("steady"), SCALE), null);
  const s = at("degrade");
  const tick = slackTick(s, SLACK, SCALE)!;
  const q = queueArc(s, SCALE)!;
  assert.equal(tick.passed, true);
  near(tick.at - q.start, 16_000 / SCALE, 1e-12);
  // The hatch runs 59 ms past the tick.
  near((q.end - tick.at) * SCALE, 59_000, 1e-6);
  // Clamped to the downlink arc when the wait is shorter than the slack.
  const adapt = at("adapt", FX.pathCollapses);
  const down = ringArcs(adapt, SCALE).find((a) => a.stage === "downlinkUs")!;
  assert.equal(slackTick(adapt, SLACK, SCALE)!.at, down.end);
  assert.equal(slackTick(adapt, SLACK, SCALE)!.passed, false);
  assert.equal(slackTick(at("input"), SLACK, SCALE), null);
});

test("adapt overruns the first lap by 750 microseconds", () => {
  const s = at("adapt");
  assert.equal(s.roundTripUs - SCALE, 750);
  assert.equal(ringEnd(s, SCALE).toFixed(3), "1.018");
  assert.equal(queueArc(s, SCALE), null);
});

test("the late-frame tally is 9 of 133 at degrade and 38 of 241 at adapt", () => {
  assert.equal(lateTally(at("idle")), null);
  assert.deepEqual(lateTally(at("steady")), { bars: 0, more: 0, late: 0, sent: 121, text: "0 late of 121 sent" });
  assert.equal(lateTally(at("degrade"))!.text, "9 late of 133 sent");
  assert.equal(lateTally(at("degrade"))!.bars, 9);
  assert.equal(lateTally(at("adapt"))!.text, "38 late of 241 sent");
  assert.equal(lateTally(at("adapt"))!.bars, 38);
  const many = lateTally({ ...at("adapt"), framesPastDeadline: 117 })!;
  assert.deepEqual([many.bars, many.more], [40, 77]);
});

test("the local PC's ring is 13,000 / scale of a lap on the stream's scale", () => {
  const ledger = FX.arithmetic.localLedgerUs;
  const local = localState(at("photon"), ledger);
  assert.equal(local.roundTripUs, 13_000);
  assert.equal(local.roundTripUs, FX.arithmetic.localRoundTripUs);
  assert.equal(local.networkUs, 0);
  assert.equal(ringEnd(local, SCALE), 13_000 / 42_500);
  assert.equal(Math.round(ringEnd(local, SCALE) * 100), 31);
  const arcs = ringArcs(local, SCALE, { gpu: "gpu-space" });
  assert.deepEqual(arcs.map((a) => [a.stage, a.regionId, a.us]), [
    ["inputUs", "controls", 1_000],
    ["renderUs", "gpu-space", 7_000],
    ["displayUs", "display", 5_000],
  ]);
  // It fills with the stream's click and never passes its own total.
  assert.equal(localState(at("idle"), ledger).roundTripUs, 0);
  assert.equal(localState(at("input"), ledger).roundTripUs, 1_000);
  assert.equal(localState(at("render"), ledger).roundTripUs, 8_000);
  assert.equal(localState(at("degrade"), ledger).roundTripUs, 13_000);
  assert.equal(lateTally(local), null);
});

test("the failure trace is clipped at four laps and the rest is a number", () => {
  const s = at("degrade", FX.pathCollapses);
  assert.equal(s.roundTripUs, 507_751);
  assert.ok(ringEnd(s, SCALE) > MAX_LAPS);
  assert.equal(overrunUs(s, SCALE), 507_751 - 4 * 42_500);
  const arcs = ringArcs(s, SCALE);
  const down = arcs.find((a) => a.stage === "downlinkUs")!;
  assert.equal(drawn(down)!.end, MAX_LAPS);
  // Decode and display happen past the fourth lap, so they are not drawn.
  assert.equal(drawn(arcs[arcs.length - 1]), null);
  assert.equal(labelAt(arcs[arcs.length - 1]), null);
  assert.equal(leaderAt(arcs[arcs.length - 1]), null);
  assert.equal(drawn(down)!.start, down.start);
});

test("the caption reads the ledger and keeps the illustrative wording", () => {
  assert.equal(
    ringCaption(at("photon"), SCALE),
    "42.5 ms round trip, network 23.5 ms · one full lap of 42.5 ms · stage split illustrative",
  );
  assert.equal(
    ringCaption(at("degrade"), SCALE),
    "128.58 ms round trip, network 109.58 ms · 3.03 laps of 42.5 ms · stage split illustrative",
  );
  assert.equal(
    ringCaption(at("adapt"), SCALE),
    "43.25 ms round trip, network 26.25 ms · 1.02 laps of 42.5 ms · stage split illustrative",
  );
  assert.equal(
    ringCaption(localState(at("photon"), FX.arithmetic.localLedgerUs), SCALE),
    "13 ms round trip, network 0 ms · 31% of a 42.5 ms lap · stage split illustrative",
  );
  for (const s of FX.healthy) assert.match(ringCaption(s, SCALE), /illustrative$/);
});

test("the track clears the regions, each lap sits one unit outside the last", () => {
  for (const laps of [0, 0.1, 0.3, 0.45, 0.6, 0.85, 0.95, 1, 1.5, 2.25, 3.99, 4]) {
    const p = pointAt(laps, TRACK);
    const outside = p.x < 3 || p.x > 97 || p.y < 4 || p.y > 54;
    assert.ok(outside, `lap ${laps} is over the regions`);
    near(Math.hypot(p.nx, p.ny), 1, 1e-9);
  }
  // The same fraction of a lap is the same place round the map, a lap out.
  for (const f of [0.1, 0.4, 0.7, 0.9]) {
    const a = pointAt(f, TRACK);
    const b = pointAt(f + 1, TRACK);
    near(b.x - a.x, a.nx, 1e-9);
    near(b.y - a.y, a.ny, 1e-9);
  }
  // Stages sit on the side of the map where they live.
  const mid = (stage: string) => {
    const a = ringArcs(at("photon"), SCALE).find((x) => x.stage === stage)!;
    return pointAt((a.start + a.end) / 2, TRACK);
  };
  assert.equal(mid("uplinkUs").ny, 1); // along the bottom
  assert.equal(mid("downlinkUs").ny, -1); // back along the top
  assert.equal(mid("encodeUs").nx, 1); // up the rig's edge
  assert.equal(mid("displayUs").nx, -1); // down the device's edge
});

test("an arc's path starts and ends where pointAt says, and is empty for nothing", () => {
  assert.equal(arcPath(0.5, 0.5, TRACK), "");
  const pts = arcPoints(0.2, 2.6, TRACK);
  const a = pointAt(0.2, TRACK);
  const b = pointAt(2.6, TRACK);
  near(pts[0].x, a.x);
  near(pts[pts.length - 1].y, b.y);
  assert.match(arcPath(0.2, 2.6, TRACK), /^M [\d.-]+ [\d.-]+( L [\d.-]+ [\d.-]+)+$/);
  // An outer lap is longer on the page only at its corners.
  assert.ok(pathLength(arcPoints(1, 2, TRACK)) > pathLength(arcPoints(0, 1, TRACK)));
});

test("labels go on arcs of at least 8% of a lap, and are readable on the panel", () => {
  const labelled = ringArcs(at("photon"), SCALE)
    .filter((a) => a.end - a.start >= LABEL_SHARE)
    .map((a) => a.stage);
  assert.deepEqual(labelled, ["uplinkUs", "renderUs", "downlinkUs", "displayUs"]);
  assert.ok(contrast(RING_LABEL, RING_PANEL) >= 4.5);
  assert.ok(contrast(RING_DANGER, RING_PANEL) >= 4.5);
});

test("the queue line and the notch say what the hatch, the tick and the clip are", () => {
  assert.equal(queueCaption(at("steady"), SLACK), "");
  assert.equal(
    queueCaption(at("degrade"), SLACK),
    "Hatched: 75 ms waiting in the queue · tick: the 16 ms slack, passed by 59 ms",
  );
  assert.equal(
    queueCaption(at("adapt", FX.pathCollapses), SLACK),
    "Hatched: 0.003 ms waiting in the queue · tick: the 16 ms slack, not passed",
  );
  assert.equal(notchLabel(at("degrade"), SCALE), "one lap = 42.5 ms");
  assert.equal(
    notchLabel(at("degrade", FX.pathCollapses), SCALE),
    "one lap = 42.5 ms · +337.75 ms past 4 laps, not drawn",
  );
});
