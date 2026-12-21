// DCI-296: what ServerView draws of Dell's verdict. The orders are saved from
// the backend and kept current by backend/tests/test_frontend_fixture.py.
import { describe, expect, it } from "vitest";
import orders from "./fixtures/orders.json";
import options from "./fixtures/options.json";
import type { Options, Order } from "./types";
import {
  ceilingText,
  classText,
  cpuBarText,
  gapText,
  verdictDescription,
  verdictGlyphs,
} from "./verdictGlyphs";

const OPTIONS = options as unknown as Options;
const SAVED = orders as unknown as Record<string, { order: Order; coldPlates: number[] }>;

function glyphs(id: string, step = 0) {
  const { order, coldPlates } = SAVED[id];
  const klass = OPTIONS.classes.find((c) => c.id === order.ashrae)!;
  return verdictGlyphs(order, {
    heatsinkLineW: OPTIONS.storeHeatsinkLineWatts,
    classMinC: klass.minC,
    coldPlates: coldPlates[step],
  });
}

describe("verdictGlyphs", () => {
  it("the default order needs liquid and runs 260 W past the heat-sink line", () => {
    const g = glyphs("9755/10x25/A2");
    expect(g.coolant).toBe("needed");
    expect(g.cpuBar).toEqual({ watts: 500, scaleW: 500, lineW: 240, overW: 260 });
    expect(g.fanTier).toBeNull();
    expect(g.ruler).toEqual({ minC: 5, maxC: 45, classId: "A2", classLo: 10, classHi: 35, ceilingC: null, gapC: 0 });
    expect(cpuBarText(g.cpuBar)).toBe("260 W over the 240 W line");
    expect(ceilingText(g)).toBe("Dell's cell: Require DLC, no air inlet limit given");
  });

  it("the coolant is fitted once the trace has fitted the modules", () => {
    expect(SAVED["9755/10x25/A2"].coldPlates).toEqual([0, 2, 2, 2, 2, 2, 2, 2]);
    expect(glyphs("9755/10x25/A2", 1).coolant).toBe("fitted");
    expect(glyphs("9755/10x25/A2", 7).coolant).toBe("fitted");
  });

  it("a ** cell: HPR Silver, a 30 °C ceiling and a 5 °C gap under the A2 top", () => {
    const g = glyphs("9845/10x25/A2");
    expect(g.fanTier).toBe(1);
    expect(g.fanName).toBe("HPR Silver");
    expect(g.ruler.ceilingC).toBe(30);
    expect(g.ruler.gapC).toBe(5);
    expect(g.coolant).toBe("absent");
    expect(g.cpuBar.overW).toBe(150);
    expect(gapText(g.ruler)).toBe("the room must stay at 30 °C or below");
    expect(ceilingText(g)).toBe("Dell's cell: at most 30 °C");
  });

  it("plain air on each tier has no gap", () => {
    const std = glyphs("9335/10x25/A2");
    expect([std.fanTier, std.ruler.ceilingC, std.ruler.gapC]).toEqual([0, 35, 0]);
    expect(std.cpuBar.overW).toBe(-30);
    expect(cpuBarText(std.cpuBar)).toBe("30 W under the 240 W line");
    expect(gapText(std.ruler)).toBe("");
    expect(ceilingText(std)).toBe("Dell's cell: up to 35 °C");
    expect(glyphs("9355/10x25/A2").fanTier).toBe(1);
    const platinum = glyphs("9845/8x25-a/A2");
    expect([platinum.fanTier, platinum.ruler.ceilingC, platinum.ruler.gapC]).toEqual([2, 35, 0]);
  });

  it("a processor with no matrix row gets no ceiling and no tint", () => {
    const g = glyphs("9455/10x25/A2");
    expect(g.ruler.ceilingC).toBeNull();
    expect(g.ruler.gapC).toBe(0);
    expect(g.fanTier).toBeNull();
    expect(g.coolant).toBe("absent");
    expect(ceilingText(g)).toBe("No row in Dell's matrix, so no inlet limit");
  });

  it("A3 draws its own band, and a refusal there names no ceiling", () => {
    const refused = glyphs("9355/10x25/A3");
    expect(classText(refused.ruler)).toBe("A3 room: 5 to 40 °C");
    expect(refused.ruler.ceilingC).toBeNull();
    expect(ceilingText(refused)).toBe("Dell's cell: not supported in this room class");
    const ok = glyphs("9115/no-bp/A3");
    expect([ok.fanTier, ok.ruler.classHi, ok.ruler.ceilingC, ok.ruler.gapC]).toEqual([1, 40, 40, 0]);
  });

  it("the bar's line is the backend's constant, at the line and under it", () => {
    const { order } = SAVED["9335/10x25/A2"];
    const at = verdictGlyphs({ ...order, cpuTdpWatts: 240 }, { heatsinkLineW: 240, classMinC: 10, coldPlates: 0 });
    expect(cpuBarText(at.cpuBar)).toBe("at the 240 W line");
    expect(OPTIONS.storeHeatsinkLineWatts).toBe(240);
  });

  it("the description says everything the layers draw", () => {
    const d = verdictDescription(glyphs("9845/10x25/A2"));
    for (const part of ["A2 room: 10 to 35 °C", "at most 30 °C", "top 5 °C", "390 W", "150 W over the 240 W line", "HPR Silver", "letter V"]) {
      expect(d).toContain(part);
    }
    expect(verdictDescription(glyphs("9755/10x25/A2"))).toContain("Dell's table requires liquid here");
    expect(verdictDescription(glyphs("9755/10x25/A2", 1))).toContain("DLC modules are fitted");
  });
});
