// DCI-338: the Wi-Fi planner's formats and sentences, on the backend's own
// figures (backend/tests/test_wifi_edge.py pins them).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  fmtChance,
  fmtPort,
  fmtRate,
  mcsSpan,
  portSentence,
  portState,
  ringOpacity,
  scaleX,
} from "../src/wifi.ts";

test("rates read in the unit a reader expects", () => {
  assert.equal(fmtRate(3533.35), "3.53 Gb/s");
  assert.equal(fmtRate(880.4), "880 Mb/s");
  assert.equal(fmtPort(2.5), "2.5 GbE");
});

test("a chance is odds when small and a percentage when not", () => {
  assert.equal(fmtChance(4.2813e-5), "1 in 23,000");
  assert.equal(fmtChance(0.2887), "29%");
  assert.equal(fmtChance(0.0078), "1 in 130");
  assert.equal(fmtChance(0.034), "3.4%");
  assert.equal(fmtChance(0), "never");
  assert.equal(fmtChance(1), "always");
  assert.equal(fmtChance(2.9e-14), "less than 1 in a trillion");
});

test("the three port states, on the planner's opening answer and its tie", () => {
  const slow = { portGbe: 2.5, ipGoodputGbps: 2.438, fits: false, headroomPct: -44.9 };
  const mid = { portGbe: 5, ipGoodputGbps: 4.876, fits: true, headroomPct: 27.5 };
  const tie = { portGbe: 5, ipGoodputGbps: 4.876, fits: true, headroomPct: 0.06 };
  const over = { portGbe: 5, ipGoodputGbps: 4.876, fits: false, headroomPct: -0.5 };
  assert.equal(portState(slow), "caps");
  assert.equal(portState(mid), "fits");
  assert.equal(portState(tie), "tie");
  assert.equal(portState(over), "tie");
  assert.match(portSentence(slow), /caps the access point: the radios could send 45% more/);
  assert.match(portSentence(mid), /^5 GbE carries 4\.88 Gb\/s, with 28% of the port to spare\.$/);
  assert.match(portSentence(tie), /to within the model's precision/);
});

test("the scale clamps", () => {
  assert.equal(scaleX(5, 10, 70, 500), 320);
  assert.equal(scaleX(12, 10, 70, 500), 570);
  assert.equal(scaleX(-1, 10, 70, 500), 70);
  assert.equal(scaleX(1, 0, 70, 500), 70);
});

test("faster rings are drawn stronger and a dead ring not at all", () => {
  assert.equal(ringOpacity(null), 0);
  assert.equal(ringOpacity(0), 0.12);
  assert.equal(ringOpacity(13), 0.8);
  assert.ok(ringOpacity(7) > ringOpacity(6));
});

test("a radio's span of rates", () => {
  assert.equal(mcsSpan([{ mcs: 13 }, { mcs: 9 }, { mcs: 5 }]), "MCS 5 to 13");
  assert.equal(mcsSpan([{ mcs: 4 }]), "MCS 4");
  assert.equal(mcsSpan([{ mcs: 2 }, { mcs: 0 }, { mcs: null }]), "MCS 0 to 2, and no link at the edge");
  assert.equal(mcsSpan([{ mcs: null }]), "no link");
});
