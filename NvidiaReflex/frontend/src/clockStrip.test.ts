import { describe, expect, it } from "vitest";
// The backend's mode rows; tests/test_clock_strip.py keeps this equal to the
// engine.
import fixture from "./clockStrip.fixture.json";
import { axisMax, gapBar, laneBars, laneEnd, lanesFor, overlapSum, sumGhost } from "./clockStrip";
import type { ModeRow } from "./types";

const rows = fixture as ModeRow[];
const all = new Set(rows[0].spansMs.map((s) => s.stage));
const row = (id: string) => rows.find((r) => r.id === id) as ModeRow;

describe("the default lanes", () => {
  const [on, off] = lanesFor(rows, null, "gpu-bound") as [ModeRow, ModeRow];
  it("end at 23.5 and 40.0 ms", () => {
    expect(laneEnd(on)).toBe(23.5);
    expect(laneEnd(off)).toBe(40);
    expect(laneEnd(off) - laneEnd(on)).toBe(16.5);
  });
  it("hatch 1.5 ms on and 1.0 ms off, as the engine's overlap", () => {
    expect(overlapSum(laneBars(on, all))).toBe(1.5);
    expect(overlapSum(laneBars(off, all))).toBe(1.0);
  });
  it("leave a gap from 10.5 to 26.5 on the off lane only", () => {
    expect(gapBar(on, all)).toBeNull();
    expect(gapBar(off, all)).toMatchObject({ start: 10.5, end: 26.5, backPressureMs: 6, queueMs: 10 });
  });
  it("end their ghost bars at 25 and 41, the longest setting on the axis", () => {
    expect([sumGhost(on), sumGhost(off)]).toEqual([25, 41]);
    expect(axisMax(rows)).toBe(41);
  });
});

describe("every row", () => {
  it("hatches exactly its overlap", () => {
    for (const r of rows) expect(overlapSum(laneBars(r, all))).toBe(r.overlapMs);
  });
  it("draws two identical lanes to 19 ms when CPU-bound", () => {
    for (const id of ["cpu-off", "cpu-reflex"]) {
      const [on, off] = lanesFor(rows, id, "gpu-bound") as [ModeRow, ModeRow];
      expect(laneBars(on, all)).toEqual(laneBars(off, all));
      expect(laneEnd(on)).toBe(19);
      expect(gapBar(off, all)).toBeNull();
    }
  });
  it("puts the driver setting above Reflex off", () => {
    const [top, off] = lanesFor(rows, "gpu-driver-ultra", "gpu-bound") as [ModeRow, ModeRow];
    expect([top.id, off.id]).toEqual(["gpu-driver-ultra", "gpu-off"]);
    expect(laneEnd(top)).toBe(30);
  });
});

describe("playback", () => {
  it("marks only the reached stages", () => {
    const bars = laneBars(row("gpu-reflex"), new Set(["peripheral", "sample"]));
    expect(bars.filter((b) => b.reached).map((b) => b.stage)).toEqual(["peripheral", "sample"]);
    expect(gapBar(row("gpu-off"), new Set())?.reached).toBe(false);
  });
});
