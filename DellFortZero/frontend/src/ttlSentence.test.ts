import { describe, expect, it } from "vitest";
import { dominantKnob } from "./ttlSentence";

describe("dominantKnob", () => {
  it("names the TTL when nothing revokes", () => {
    expect(dominantKnob(300, null, 0.023)).toMatch(/TTL is the security knob/);
  });
  it("names the detection delay whenever D < T/2", () => {
    for (const [t, d] of [[300, 20], [60, 20], [41, 20]]) {
      expect(dominantKnob(t, d, 0.05)).toMatch(/^The detection delay dominates/);
    }
  });
  it("turns at D = 2T/3, where the two knobs weigh the same", () => {
    expect(dominantKnob(40, 26, 0.05)).toMatch(/^The detection delay dominates/);
    expect(dominantKnob(40, 27, 0.05)).toMatch(/^The TTL still dominates/);
    expect(dominantKnob(30, 90, 0.05)).toMatch(/^The TTL still dominates/);
  });
  it("says when the engine is saturated", () => {
    expect(dominantKnob(40, 20, null)).toMatch(/cannot carry this lifetime/);
    expect(dominantKnob(40, 20, 0.05)).not.toMatch(/cannot carry/);
  });
});
