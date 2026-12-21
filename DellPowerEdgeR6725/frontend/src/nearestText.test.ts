// DCI-299: the words on each nearest-order line. The moves are saved from the
// backend (backend/tests/test_frontend_fixture.py).
import { describe, expect, it } from "vitest";
import nearest from "./fixtures/nearest.json";
import type { NearestResponse } from "./types";
import { moveCost, moveHeading, moveKey, moveOrder, moveRequest } from "./nearestText";

const SAVED = nearest as unknown as Record<string, NearestResponse>;
const DEFAULT = SAVED["9755/10x25/A2"];

describe("nearest-order lines", () => {
  it("the default order's first move keeps the chassis and gains 32 cores", () => {
    const m = DEFAULT.moves[0];
    expect(moveHeading(m)).toBe("Change the processor");
    expect(moveOrder(m)).toBe("EPYC 9845 (160 cores, 390 W) in 10 x 2.5-inch SAS/SATA at A2");
    expect(moveCost(m, DEFAULT.classMaxInletC)).toEqual(["32 more cores", "room at most 30 °C, not 35"]);
    expect(moveRequest(m)).toEqual({ cpu: "9845", chassis: "10x25", ashrae: "A2" });
  });

  it("the list is the backend's, in its order", () => {
    expect(DEFAULT.moves.map((m) => `${m.cpuModel}/${m.chassisId}`)).toEqual([
      "9845/10x25", "9825/10x25", "9745/10x25", "9755/16xe3s", "9755/8x25-a",
    ]);
    expect(moveCost(DEFAULT.moves[2], 35)).toEqual(["same core count", "room at most 30 °C, not 35"]);
    expect(moveHeading(DEFAULT.moves[3])).toBe("Change the chassis");
    expect(moveCost(DEFAULT.moves[3], 35)).toEqual(["6 drive bays more", "a different drive type", "room at most 30 °C, not 35"]);
    expect(moveCost(DEFAULT.moves[4], 35)).toEqual(["2 drive bays fewer", "room at most 30 °C, not 35"]);
  });

  it("the full-class moves say so", () => {
    const [cpu, both] = DEFAULT.fullClass;
    expect(moveCost(cpu, 35)).toEqual(["96 fewer cores", "room up to the full 35 °C"]);
    expect(moveHeading(both)).toBe("Change the processor and the chassis");
    expect(moveCost(both, 35)).toEqual(["32 more cores", "6 drive bays more", "a different drive type", "room up to the full 35 °C"]);
  });

  it("a capped order has no air list and a full-class one", () => {
    const capped = SAVED["9845/10x25/A2"];
    expect(capped.moves).toEqual([]);
    expect(capped.fullClass.map(moveHeading)).toEqual([
      "Change the chassis", "Change the processor", "Change the processor and the chassis",
    ]);
  });

  it("an A3 refusal stays at A3", () => {
    const hot = SAVED["9355/10x25/A3"];
    expect(hot.moves.every((m) => m.ashrae === "A3")).toBe(true);
    expect(moveCost(hot.moves[0], hot.classMaxInletC)).toEqual(["16 fewer cores", "room up to the full 40 °C"]);
    // Every full-class move is already in the list, so the page repeats none.
    const listed = new Set(hot.moves.map(moveKey));
    expect(hot.fullClass.every((m) => listed.has(moveKey(m)))).toBe(true);
    expect(DEFAULT.fullClass.some((m) => new Set(DEFAULT.moves.map(moveKey)).has(moveKey(m)))).toBe(false);
  });
});
