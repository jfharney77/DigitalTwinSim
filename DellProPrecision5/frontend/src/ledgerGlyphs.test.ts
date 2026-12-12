import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BoardView } from "./components/BoardView";
import anatomyJson from "./fixtures/anatomy.json";
// repair_ledger() for every region, as built and soldered down;
// backend/tests/test_frontend_fixture.py keeps it equal to the backend.
import ledger from "./fixtures/ledger.json";
import traceJson from "./fixtures/trace.json";
import { attachMarks, lensTag, memoryBars, retireSet } from "./ledgerGlyphs";
import type { LaptopAnatomy, RepairLedger, UpgradeState } from "./types";

const map = anatomyJson as unknown as LaptopAnatomy;
const trace = traceJson as unknown as UpgradeState[];
const soldered: LaptopAnatomy = {
  ...map,
  regions: map.regions.map((r) => (r.id === "lpcamm2" ? { ...r, attach: "soldered" } : r)),
};
const SOLDERED_PARTS = ["charger", "connector", "dgpu", "soc", "vram"];

describe("retireSet against repair_ledger()", () => {
  it("covers all ten regions", () => expect(map.regions).toHaveLength(10));
  for (const [name, anatomy] of [["real", map], ["soldered", soldered]] as const) {
    it(`matches the backend for every region (${name})`, () => {
      const table = ledger[name] as unknown as Record<string, RepairLedger>;
      for (const r of anatomy.regions) {
        const set = retireSet(anatomy, r.id);
        expect([...set.parts].sort(), r.id).toEqual([...table[r.id].partsRetired].sort());
        expect(set.mainboard ? 1 : 0, r.id).toBe(table[r.id].mainboardsReplaced);
      }
    });
  }
  it("retires five parts and the board for any soldered part", () => {
    for (const id of SOLDERED_PARTS) {
      expect([...retireSet(map, id).parts].sort()).toEqual(SOLDERED_PARTS);
      expect(lensTag(retireSet(map, id))).toBe("takes the mainboard and 4 other parts");
    }
  });
  it("retires the module and the separate parts alone", () => {
    for (const id of ["lpcamm2", "ssd", "battery", "thermal", "base-cover"]) {
      expect(retireSet(map, id)).toEqual({ parts: [id], mainboard: false });
      expect(lensTag(retireSet(map, id))).toBe("leaves alone");
    }
  });
});

describe("attachMarks", () => {
  const marks = (id: string) => attachMarks(map.regions.find((r) => r.id === id)!);
  it("gives every part a glyph of its own kind, inside the part", () => {
    for (const r of map.regions) {
      const want = { soldered: "dot", module: "screw", separate: "tab" }[r.attach];
      const all = attachMarks(r);
      expect(all.length).toBeGreaterThan(0);
      for (const m of all) {
        expect(m.kind).toBe(want);
        const x = m.kind === "tab" ? m.x : m.cx;
        expect(x).toBeGreaterThanOrEqual(r.x);
        expect(x).toBeLessThanOrEqual(r.x + r.w);
      }
    }
  });
  it("has screws on the memory and none on the processor", () => {
    expect(marks("lpcamm2")).toHaveLength(2);
    expect(marks("soc").every((m) => m.kind === "dot")).toBe(true);
    expect(marks("connector")).toHaveLength(2);
  });
});

describe("memoryBars over the nine states", () => {
  const gb = (i: 0 | 1 | 2) => trace.map((s) => memoryBars(s)[i].gb);
  it("reads installed, usable and paged", () => {
    expect(gb(0)).toEqual([16, 16, 16, 0, 64, 64, 64, 64, 64]);
    expect(gb(1)).toEqual([16, 0, 0, 0, 0, 0, 0, 64, 64]);
    expect(gb(2)).toEqual([24, 0, 0, 0, 0, 0, 0, 0, 0]);
  });
  it("is full and empty at once during fit, close and train", () => {
    for (const s of trace.filter((t) => ["fit", "close", "train"].includes(t.phase))) {
      expect(memoryBars(s).map((b) => b.share)).toEqual([1, 0, 0]);
    }
  });
});

describe("BoardView with the lens", () => {
  const draw = (selected: string | null) =>
    renderToStaticMarkup(createElement(BoardView, { anatomy: map, lens: true, selected, upgrade: trace[0] }));
  const hatched = (svg: string) => [...svg.matchAll(/data-leaves="([^"]+)"/g)].map((m) => m[1]).sort();
  it("hatches the five soldered parts and the board outline", () => {
    for (const id of SOLDERED_PARTS) {
      const svg = draw(id);
      expect(hatched(svg)).toEqual([...SOLDERED_PARTS, "mainboard"].sort());
      expect(svg).toContain("takes the mainboard and 4 other parts");
    }
  });
  it("hatches the module alone", () => {
    expect(hatched(draw("lpcamm2"))).toEqual(["lpcamm2"]);
    expect(draw("lpcamm2")).toContain("leaves alone");
  });
  it("hatches nothing with nothing selected", () => {
    expect(hatched(draw(null))).toEqual([]);
  });
  it("draws the three bars with their numbers", () => {
    expect(draw(null)).toContain("installed 16 GB");
    expect(draw(null)).toContain("paged to disk 24 GB");
  });
});
