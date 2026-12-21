import assert from "node:assert/strict";
import test from "node:test";
import { carryOf, carryWord, pairLabel, pairsSentence } from "../src/pairs.ts";

test("only the four fast pairs have a carry", () => {
  const pairs = ["dp", "dp", "usb3", "usb3"] as const;
  assert.equal(carryOf("pair-1", pairs), "dp");
  assert.equal(carryOf("pair-4", pairs), "usb3");
  assert.equal(carryOf("usb2-pair", pairs), null);
  assert.equal(carryOf("pair-5", pairs), null);
  assert.equal(carryOf("pair-1", undefined), null);
});

test("labels say what the pair carries", () => {
  assert.equal(carryWord("dp"), "picture");
  assert.equal(pairLabel("Pair 3", "usb3"), "Pair 3: USB 3");
  assert.equal(pairLabel("Pair 3", "idle"), "Pair 3: unused");
  assert.equal(pairLabel("Pair 3", null), "Pair 3");
});

test("the sentence counts both uses", () => {
  assert.equal(
    pairsSentence(["dp", "dp", "usb3", "usb3"]),
    "Of the USB-C cable's four fast pairs, 2 carry picture and 2 carry USB 3.",
  );
  assert.equal(
    pairsSentence(["dp", "dp", "dp", "dp"]),
    "Of the USB-C cable's four fast pairs, 4 carry picture and none carries USB 3.",
  );
  assert.equal(
    pairsSentence(["idle", "idle", "idle", "idle"]),
    "None of the USB-C cable's four fast pairs is in use.",
  );
  assert.equal(pairsSentence(undefined), "");
});
