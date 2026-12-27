import assert from "node:assert/strict";
import { test } from "node:test";
import { SCAN_SLOWDOWN, fmtPct, gauge, scanSeconds, scanSpoken, scanText } from "../src/scan.ts";

const none = {
  input: "none" as const, portCeilingMhz: 0, requestedClockMhz: 0, requestedUsePct: 0,
  refreshHzDelivered: 0, pixelClockMhz: 0, linkUsePct: 0, streamGbps: 0, linkGbps: 0,
};
// The trace's own states (backend/app/engine.py).
const hdmiPlug = { ...none, input: "hdmi" as const, portCeilingMhz: 600 };
const hdmi320 = { ...hdmiPlug, requestedClockMhz: 810.88, requestedUsePct: 135.147 };
const hdmi255 = {
  ...hdmiPlug, requestedClockMhz: 599.76, requestedUsePct: 99.96,
  refreshHzDelivered: 255, pixelClockMhz: 599.76, linkUsePct: 99.96,
};
const dp320 = {
  ...none, input: "displayport" as const, portCeilingMhz: 1080, requestedClockMhz: 810.88,
  requestedUsePct: 75.081, refreshHzDelivered: 320, pixelClockMhz: 810.88, linkUsePct: 75.081,
  streamGbps: 19.46, linkGbps: 25.92,
};

test("no cable, no gauge", () => {
  assert.equal(gauge(none), null);
});

test("a plugged cable with nothing asked shows its ceiling and an empty bar", () => {
  const g = gauge(hdmiPlug)!;
  assert.equal(g.cable, "cable-hdmi");
  assert.equal(g.fraction, 0);
  assert.equal(g.refused, false);
  assert.equal(g.text, "ceiling 600 MHz");
});

test("a request over the ceiling fills the bar and is marked refused", () => {
  const g = gauge(hdmi320)!;
  assert.equal(g.fraction, 1);
  assert.equal(g.refused, true);
  assert.equal(g.text, "810.88 MHz asked, 600 carried");
  assert.match(g.spoken, /135\.1 percent.*Refused/);
});

test("HDMI at 255 Hz sits at the ceiling without passing it", () => {
  const g = gauge(hdmi255)!;
  assert.equal(g.refused, false);
  assert.ok(g.fraction > 0.999 && g.fraction <= 1);
  assert.equal(g.text, "599.76 of 600 MHz");
});

test("DisplayPort reports the stream in Gb/s on the other cable", () => {
  const g = gauge(dp320)!;
  assert.equal(g.cable, "cable-dp");
  assert.ok(Math.abs(g.fraction - 0.75081) < 1e-9);
  assert.equal(g.text, "19.46 of 25.92 Gb/s");
});

test("the fraction never exceeds one", () => {
  assert.equal(gauge({ ...dp320, linkUsePct: 140 })!.fraction, 1);
});

test("the scan line is slowed a thousand times, and a faster mode is a faster line", () => {
  assert.equal(SCAN_SLOWDOWN, 1000);
  assert.ok(Math.abs(scanSeconds(3.602) - 3.602) < 1e-12);
  assert.ok(scanSeconds(2.664) < scanSeconds(3.602));
  assert.equal(scanSeconds(0), 0);
});

test("scan text names the estimate or says there is no picture", () => {
  assert.equal(scanText({ refreshHzDelivered: 0, midScreenMs: 0 }), "no picture");
  assert.equal(scanText({ refreshHzDelivered: 320, midScreenMs: 1.332 }), "top half drawn in 1.332 ms");
  assert.match(scanSpoken({ refreshHzDelivered: 320, midScreenMs: 1.332, lineTimeUs: 2.466 }), /2\.466 microseconds.*1\.332 milliseconds/);
  assert.equal(scanSpoken({ refreshHzDelivered: 0, midScreenMs: 0, lineTimeUs: 0 }), "The panel shows no picture.");
});

test("a share just under 100 keeps two decimals so a fit is not shown as 100.0", () => {
  assert.equal(fmtPct(99.96), "99.96");
  assert.equal(fmtPct(135.147), "135.1");
  assert.equal(fmtPct(75.081), "75.1");
  assert.equal(fmtPct(104.04), "104.0");
  assert.match(gauge(hdmi255)!.spoken, /99\.96 percent/);
});
