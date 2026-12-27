import { describe, expect, it } from "vitest";
import {
  chargeCell,
  coverCell,
  coverageLead,
  graphicsCell,
  hoursText,
  sweepCell,
} from "./coverage";
import type { ProfileCoverage } from "./types";

// GET /api/coverage for aurora-16, as the backend serves it
// (tests/test_aurora.py pins the same numbers).
const AURORA: ProfileCoverage = {
  profileId: "aurora-16",
  profileName: "Alienware 16 Aurora",
  family: "Aurora",
  gpu: "GeForce RTX 5060 Laptop",
  restW: 20,
  cpuBaseW: 45,
  gpuMaxW: 85,
  gpuCeilingW: 70,
  combinedCapW: 115,
  batteryWh: 96,
  floorPct: 20,
  thermalMode: "fullSpeed",
  rows: [
    {
      adapterId: "barrel-130",
      adapterName: "130 W barrel",
      adapterW: 130,
      graphicsCoveredW: 65,
      graphicsRoomW: 65,
      game: { cpuW: 27, gpuW: 85, systemW: 132, headroomW: 0, shortfallW: 2, hoursToFloor: 38.4 },
      fullLoad: { cpuW: 39.8, gpuW: 75.2, systemW: 135, headroomW: 0, shortfallW: 5, hoursToFloor: 15.4 },
      chargeWGame: 0,
    },
    {
      adapterId: "barrel-180",
      adapterName: "180 W barrel",
      adapterW: 180,
      graphicsCoveredW: 70,
      graphicsRoomW: 115,
      game: { cpuW: 27, gpuW: 85, systemW: 132, headroomW: 48, shortfallW: 0, hoursToFloor: null },
      fullLoad: { cpuW: 39.8, gpuW: 75.2, systemW: 135, headroomW: 45, shortfallW: 0, hoursToFloor: null },
      chargeWGame: 48,
    },
  ],
  sweep: [],
  note: "",
};
const [SMALL, LARGE] = AURORA.rows;

describe("hoursText", () => {
  it("keeps a decimal under ten hours and drops it above", () => {
    expect(hoursText(2.2)).toBe("about 2.2 h");
    expect(hoursText(9.6)).toBe("about 9.6 h");
    expect(hoursText(15.4)).toBe("about 15 h");
  });
  it("does not count hours past a day", () => {
    expect(hoursText(24)).toBe("more than a day");
    expect(hoursText(38.4)).toBe("more than a day");
  });
});

describe("coverCell", () => {
  it("names the shortfall and how long the pack lasts at it", () => {
    expect(coverCell(SMALL.fullLoad, 20)).toBe("5 W from the battery, about 15 h to 20%");
    expect(coverCell(SMALL.game, 20)).toBe("2 W from the battery, more than a day to 20%");
  });
  it("names the spare watts when the adapter covers the draw", () => {
    expect(coverCell(LARGE.game, 20)).toBe("covered, 48 W spare");
  });
  it("says so when the draw exactly meets the adapter", () => {
    expect(
      coverCell({ cpuW: 45, gpuW: 65, systemW: 130, headroomW: 0, shortfallW: 0, hoursToFloor: null }, 20),
    ).toBe("covered, nothing spare");
  });
});

describe("graphicsCell", () => {
  it("marks the adapter that covers all the graphics the machine allows", () => {
    expect(graphicsCell(SMALL, AURORA)).toBe("65 W");
    expect(graphicsCell(LARGE, AURORA)).toBe("70 W (all it may draw)");
  });
});

describe("chargeCell", () => {
  it("is none while the battery helps, and the spare watts otherwise", () => {
    expect(chargeCell(SMALL)).toBe("none: the battery is helping");
    expect(chargeCell(LARGE)).toBe("48 W");
  });
});

describe("sweepCell", () => {
  it("reads covered, or the shortfall and the hours", () => {
    expect(sweepCell(0, null)).toBe("covered");
    expect(sweepCell(35, 2.2)).toBe("35 W short, about 2.2 h");
  });
});

describe("coverageLead", () => {
  it("states the estimate and Dell's cap", () => {
    const lead = coverageLead(AURORA);
    expect(lead).toContain("about 20 W for the rest of the machine (the twin's estimate)");
    expect(lead).toContain("45 W for the processor");
    expect(lead).toContain("115 W together");
    expect(lead).toContain("may draw 70 W");
  });
  it("leaves the cap out for a machine that has none", () => {
    expect(coverageLead({ ...AURORA, combinedCapW: null })).not.toContain("together");
  });
});
