import assert from "node:assert/strict";
import { test } from "node:test";
import { budget, panelText, SCALE_GBPS } from "../src/budget.ts";

// The trace's own states (backend/app/engine.py).
const base = {
  host: "thunderbolt", linkGbps: 40, reservedAGbps: 0, reservedBGbps: 0, leftForDataGbps: 40,
  hubAskedGbps: 0, hubDeliveredGbps: 0, ethernetGbps: 0, usbCopyGbps: 0, secondarySupported: "n/a",
};
const one = { ...base, reservedAGbps: 17.28, leftForDataGbps: 22.72 };
const hub = { ...one, hubAskedGbps: 12.5, hubDeliveredGbps: 12.5, ethernetGbps: 2.5, usbCopyGbps: 10 };
const chain = { ...base, reservedAGbps: 17.28, reservedBGbps: 17.28, leftForDataGbps: 5.44, secondarySupported: "yes" };
const squeeze = { ...chain, hubAskedGbps: 12.5, hubDeliveredGbps: 5.44, ethernetGbps: 2.5, usbCopyGbps: 2.94 };
const usbc = {
  ...base, host: "usb-c", linkGbps: 25.92, reservedAGbps: 25.92, leftForDataGbps: 0, secondarySupported: "no",
};

const by = (b: ReturnType<typeof budget>) => Object.fromEntries(b.segments.map((s) => [s.id, s]));

test("an idle cable is all unused", () => {
  const b = budget(base);
  assert.equal(b.linkFraction, 1);
  assert.equal(by(b).free.gbps, 40);
  assert.equal(by(b).free.to, 1);
  assert.equal(b.verdict, "Nothing is using the cable yet.");
  assert.equal(b.squeezed, false);
});

test("one picture reserves 17.28 and leaves 22.72", () => {
  const b = budget(one);
  assert.ok(Math.abs(by(b).a.to - 17.28 / SCALE_GBPS) < 1e-9);
  assert.equal(by(b).a.text, "first picture 17.28");
  assert.ok(Math.abs(by(b).free.gbps - 22.72) < 1e-9);
  assert.equal(b.verdict, "22.72 Gb/s at most is left for the hub.");
});

test("with one monitor the hub gets all it asks for", () => {
  const b = budget(hub);
  assert.equal(b.squeezed, false);
  assert.equal(by(b).usb.text, "USB copy 10.00");
  assert.equal(b.verdict, "The hub asks for 12.50 Gb/s and gets all of it.");
  assert.ok(Math.abs(by(b).free.gbps - 10.22) < 1e-9);
});

test("two pictures fill 34.56 of the bar", () => {
  const b = budget(chain);
  assert.ok(Math.abs(by(b).b.to - 34.56 / SCALE_GBPS) < 1e-9);
  assert.equal(by(b).b.from, by(b).a.to);
  assert.equal(b.verdict, "5.44 Gb/s at most is left for the hub.");
});

test("with two the USB copy is squeezed and the bar is full", () => {
  const b = budget(squeeze);
  assert.equal(b.squeezed, true);
  assert.equal(b.shortGbps, 7.06);
  assert.equal(by(b).ethernet.text, "network 2.50");
  assert.equal(by(b).usb.text, "USB copy 2.94 of 10.00 asked");
  assert.ok(Math.abs(by(b).usb.to - 1) < 1e-9);
  assert.equal(by(b).free.gbps, 0);
  assert.equal(b.verdict, "The hub asks for 12.50 Gb/s and gets 5.44. The pictures keep theirs.");
  assert.match(b.spoken, /first picture 17\.28, second picture 17\.28, network 2\.50, USB copy 2\.94/);
});

test("segments never overlap and never pass the end of the bar", () => {
  for (const s of [base, one, hub, chain, squeeze, usbc]) {
    const b = budget(s);
    let at = 0;
    for (const seg of b.segments) {
      assert.ok(seg.from >= at - 1e-9 && seg.to >= seg.from && seg.to <= 1 + 1e-9);
      at = seg.to;
    }
    assert.ok(at <= b.linkFraction + 1e-9);
  }
});

test("a USB-C host is one shorter link that ends at the first monitor", () => {
  const b = budget(usbc);
  assert.ok(Math.abs(b.linkFraction - 0.648) < 1e-9);
  assert.match(b.title, /ONE DISPLAYPORT LINK, 25\.92 Gb\/s/);
  assert.match(b.verdict, /ends at the first monitor/);
  assert.equal(by(b).free.gbps, 0);
});

test("what a panel says", () => {
  assert.equal(panelText(120, "a", "n/a"), "120 Hz");
  assert.equal(panelText(0, "a", "n/a"), "standby");
  assert.equal(panelText(0, "b", "n/a"), "not connected");
  assert.equal(panelText(0, "b", "no"), "not supported");
  assert.equal(panelText(120, "b", "yes"), "120 Hz");
});
