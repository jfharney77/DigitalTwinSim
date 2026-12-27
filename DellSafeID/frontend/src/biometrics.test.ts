import { describe, expect, it } from "vitest";
import { fallbackRate, impostorAccept, logPos, oneIn, perDay, pinGuess, stackRows } from "./biometrics";
// Saved from the backend, kept current by backend/tests/test_biometrics.py.
import data from "./fixtures/biometrics.json";

const far = (id: string) => data.sensors.find((s) => s.id === id)!.farLimit;

describe("a stranger's odds", () => {
  it("reproduces every served row", () => {
    expect(data.impostor.length).toBe(6);
    for (const r of data.impostor) {
      expect(impostorAccept(far(r.sensor), r.fingers, r.tries)).toBeCloseTo(r.probability, 11);
    }
  });
  it("reads as the spec's table", () => {
    const read = data.impostor.map((r) => oneIn(impostorAccept(far(r.sensor), r.fingers, r.tries)));
    expect(read).toEqual(["1 in 100,000", "1 in 20,000", "1 in 10,000", "1 in 2,000", "1 in 5,000", "1 in 1,000"]);
  });
  it("puts ten fingers on a small reader at twice the four-digit PIN", () => {
    for (const p of data.pins) expect(pinGuess(p.digits, p.tries)).toBeCloseTo(p.probability, 12);
    expect(impostorAccept(far("small"), 10, 5) / pinGuess(4, 5)).toBeCloseTo(2, 2);
    expect(oneIn(pinGuess(4, data.tpmLockFailures))).toBe("1 in 310");
    expect(pinGuess(4, data.tpmLockFailures)).toBe(data.tpmBurst.probability);
  });
});

describe("the fleet's day", () => {
  it("reproduces both served cases", () => {
    for (const f of data.fleet) {
      const r = fallbackRate(data.users, data.signinsPerDay, data.defaultTries, f.frrGood, f.frrBad, f.badDay);
      expect(r.averageFrr).toBeCloseTo(f.averageFrr, 6);
      expect(r.firstTryFailures).toBeCloseTo(f.firstTryFailures, 3);
      expect(r.fallbacksClustered).toBeCloseTo(f.fallbacksClustered, 6);
      expect(r.fallbacksIndependent).toBeCloseTo(f.fallbacksIndependent, 6);
      expect(r.ratio).toBeCloseTo(f.ratio, 2);
    }
  });
  it("reads 0.08 flat and 12.5 on bad finger-days", () => {
    const [flat, bad] = data.fleet.map((f) =>
      fallbackRate(data.users, data.signinsPerDay, data.defaultTries, f.frrGood, f.frrBad, f.badDay),
    );
    expect(perDay(flat.fallbacksClustered)).toBe("0.080");
    expect(perDay(bad.fallbacksClustered)).toBe("12.5");
    expect(perDay(bad.fallbacksIndependent)).toBe("0.016");
    expect(perDay(bad.firstTryFailures)).toBe("580");
  });
});

describe("drawing helpers", () => {
  it("places odds on the log axis", () => {
    expect(logPos(1e-6, -6, -2)).toBe(0);
    expect(logPos(1e-4, -6, -2)).toBeCloseTo(0.5, 12);
    expect(logPos(0.5, -6, -2)).toBe(1);
  });
  it("stacks labels so no mark's line crosses one", () => {
    expect(stackRows([10, 300, 600])).toEqual([2, 1, 0]);
    expect(stackRows([300, 10, 40])).toEqual([0, 2, 1]);
  });
  it("words the ends", () => {
    expect(oneIn(0)).toBe("never");
    expect(oneIn(1)).toBe("certain");
    expect(perDay(0)).toBe("0");
  });
});
