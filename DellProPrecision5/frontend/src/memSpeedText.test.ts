import { describe, expect, it } from "vitest";
import { oneFaultText, passText, penaltyText, secondsText, timesText } from "./memSpeedText";
import type { PassRow, SpeedPeer } from "./types";

const peer = (modulePenaltyPercent: number, isThisModule = false): SpeedPeer => ({
  label: "x", capacity: "16 GB", mtps: 1, peakGbPerS: 1, isThisModule, modulePenaltyPercent,
});
const paged: PassRow = {
  label: "before", memoryGb: 16, mtps: 8533, soldered: false, pagedGb: 24,
  secondsBest: 24.12, secondsLru: 40, timesSlowerBest: 82.3, timesSlowerLru: 136.5,
  secondsOneFaultAtATime: 444, estimate: true,
};
const resident: PassRow = {
  ...paged, label: "after", memoryGb: 64, pagedGb: 0, secondsBest: 0.29, secondsLru: 0.29,
  timesSlowerBest: 1, timesSlowerLru: 1, secondsOneFaultAtATime: null, estimate: false,
};

describe("memSpeedText", () => {
  it("names the direction of the difference", () => {
    expect(penaltyText(peer(11.1))).toBe("module is 11.1% slower");
    expect(penaltyText(peer(-14.3))).toBe("module is 14.3% faster");
    expect(penaltyText(peer(0, true))).toBe("this module");
  });
  it("keeps 0.29 s and 0.26 s apart", () => {
    expect(secondsText(0.29)).toBe("0.29 s");
    expect(secondsText(0.26)).toBe("0.26 s");
    expect(secondsText(24.12)).toBe("24.1 s");
  });
  it("gives a range and says estimate only when paging", () => {
    expect(passText(paged)).toBe("24.1 s to 40.0 s (estimate)");
    expect(passText(resident)).toBe("0.29 s");
    expect(timesText(paged)).toBe("about 82 to 137 times longer");
    expect(timesText(resident)).toBe("the yardstick");
    expect(timesText({ ...resident, timesSlowerBest: 0.9 })).toBe("0.9 times the yardstick");
  });
  it("turns the one-fault figure into minutes", () => {
    expect(oneFaultText(paged)).toBe("about 7.4 min");
    expect(oneFaultText(resident)).toBe("nothing paged");
  });
});
