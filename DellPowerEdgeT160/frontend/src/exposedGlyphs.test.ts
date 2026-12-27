import { describe, expect, it } from "vitest";
// tests/test_exposed_regions.py keeps this equal to the engine.
import fixture from "./fixtures/exposed.json";
import { downtimeCells, hoursPerCell, rings } from "./exposedGlyphs";
import type { CellKind } from "./exposedGlyphs";

const year = fixture.builds["as-traced"];
const at = (phase: string) => year.find((s) => s.phase === phase)!;
const draw = (s: (typeof year)[number]) => rings(fixture.regions, s.exposed_regions, s.failed_regions);
const sum = (cells: ReturnType<typeof downtimeCells>, kind: CellKind) =>
  cells.filter((c) => c.kind === kind).reduce((n, c) => n + c.hours, 0);

describe("rings", () => {
  it("are two at delivery and three while the mirror is short", () => {
    expect(draw(year[0]).map((r) => r.id)).toEqual(["psu", "cpu"]);
    expect(draw(year[11]).map((r) => r.id)).toEqual(["psu", "cpu", "drive-1"]);
  });
  it("equal the hero counter on every step of every build", () => {
    for (const steps of Object.values(fixture.builds))
      for (const s of steps) expect(draw(s)).toHaveLength(s.exposed_single_points);
  });
  it("are solid on the supply only when the supply fails", () => {
    for (const s of year)
      expect(draw(s).find((r) => r.id === "psu")!.failed).toBe(s.phase === "psufail");
  });
  it("refuse an unknown region", () => {
    expect(() => rings(fixture.regions, ["power supply"])).toThrow();
  });
});

describe("the downtime band", () => {
  it("matches both ledgers on every step of every build", () => {
    for (const steps of Object.values(fixture.builds)) {
      const total = steps[steps.length - 1].downtime_hours;
      for (const s of steps) {
        const cells = downtimeCells(s.planned_downtime_hours, s.unplanned_downtime_hours, total, 100);
        expect(sum(cells, "planned")).toBeCloseTo(s.planned_downtime_hours);
        expect(sum(cells, "unplanned")).toBeCloseTo(s.unplanned_downtime_hours);
        const last = cells[cells.length - 1];
        expect(last.x + last.w).toBeLessThanOrEqual(100);
      }
    }
  });
  it("is empty before the fault and ends on 24 cells and a half", () => {
    expect(downtimeCells(0, 0, 24.5, 100).every((c) => c.kind === "ahead")).toBe(true);
    const end = at("yearend");
    const cells = downtimeCells(end.planned_downtime_hours, end.unplanned_downtime_hours, 24.5, 100);
    expect(cells.map((c) => c.kind)).toEqual(["planned", ...Array(24).fill("unplanned")]);
    expect(cells[0].hours).toBe(0.5);
  });
  it("draws the one-drive year and falls back to two-hour cells past 60", () => {
    expect(downtimeCells(0, 53.5, 53.5, 100)).toHaveLength(54);
    expect(hoursPerCell(60)).toBe(1);
    expect(downtimeCells(0, 61, 61, 100)).toHaveLength(31);
  });
  it("draws nothing for a year with no downtime", () => {
    expect(downtimeCells(0, 0, 0, 100)).toEqual([]);
  });
});
