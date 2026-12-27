import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import {
  balanceMark, bankArrows, exitArrows, FLIPPED_OUT, FULL_SPEED_BANKS, layoutBalance,
  pressureColumn, REAR_SHARE, seamTicks, squareLaw, VENT_K,
} from "./airGlyphs";
import { TowerView } from "./components/TowerView";
// All saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import anatomyJson from "./fixtures/anatomy.json";
import fans from "./fixtures/fans.json";
import layoutsJson from "./fixtures/layouts.json";
import traceJson from "./fixtures/trace.json";
import type { AirflowState, LayoutRow, TowerAnatomy } from "./types";

const map = anatomyJson as unknown as TowerAnatomy;
const trace = traceJson as unknown as AirflowState[];
const rows = layoutsJson as unknown as LayoutRow[];
const row = (id: string) => rows.find((r) => r.id === id)!;
const banksOf = (s: AirflowState) => [
  { id: "fans-front", cfm: s.frontCfm },
  { id: "fans-bottom", cfm: s.bottomCfm },
  { id: "fans-top", cfm: s.topCfm },
];
const peak = trace.find((s) => s.phase === "peak")!;

describe("the constants copied from the engine", () => {
  it("match FANS, LAYOUTS, the vent split and VENT_K", () => {
    expect(FULL_SPEED_BANKS).toEqual(fans.banks);
    expect([...FLIPPED_OUT].sort()).toEqual([...fans.flippedOut].sort());
    expect(VENT_K).toBe(fans.ventK);
    for (const r of rows) {
      const b = layoutBalance(r);
      const vents = (fans.vents as Record<string, Record<string, number>>)[r.id];
      expect([b.rear, b.slot]).toEqual([vents["rear-vent"], vents["slot-vent"]]);
    }
    expect(REAR_SHARE).toBe(0.8);
  });
});

describe("arrows", () => {
  it("are widest at the front, then bottom, then top, and rear over slot", () => {
    const [front, bottom, top] = bankArrows(map.regions, banksOf(peak));
    expect(front.width).toBeGreaterThan(bottom.width);
    expect(bottom.width).toBeGreaterThan(top.width);
    const [rear, slot] = exitArrows(map.regions, peak.rearVentCfm, peak.slotVentCfm, 0);
    expect(rear.width).toBeGreaterThan(slot.width);
    expect([rear.cfm, slot.cfm]).toEqual([230, 58]);
  });
  it("let out what comes in, on every step", () => {
    for (const s of trace) {
      const out = exitArrows(map.regions, s.rearVentCfm, s.slotVentCfm, 0).reduce((n, a) => n + a.cfm, 0);
      expect(out).toBe(s.intakeCfm);
      expect(balanceMark(banksOf(s), s.rearVentCfm, s.slotVentCfm, 0)).toBe(s.intakeCfm ? `= ${s.intakeCfm} in` : null);
    }
  });
  it("turn the top and bottom round when flipped", () => {
    const b = layoutBalance(row("flipped"));
    const arrows = bankArrows(map.regions, b.banks);
    expect(arrows.filter((a) => a.out).map((a) => a.id).sort()).toEqual(["fans-bottom", "fans-top"]);
    const top = arrows.find((a) => a.id === "fans-top")!;
    expect(top.y2).toBeLessThan(top.y1); // up, out of the roof
  });
  it("add one 55 CFM arrow for the rear fan", () => {
    const b = layoutBalance(row("add-rear-fan"));
    expect([b.fanOut, b.rear + b.slot, b.pa]).toEqual([55, 425, 12.5]);
    expect(exitArrows(map.regions, b.rear, b.slot, b.fanOut).map((a) => a.cfm)).toEqual([340, 55, 85]);
  });
});

describe("pressure", () => {
  it("fills the column at 16 Pa and follows the square law", () => {
    expect(pressureColumn(16)).toEqual({ h: 1, negative: false, label: "16 Pa" });
    for (const [cfm, pa] of squareLaw()) expect(pa).toBeCloseTo((cfm / 120) ** 2, 9);
    expect(squareLaw()[squareLaw().length - 1]).toEqual([480, 16]);
    for (const s of trace) expect(Math.round((s.intakeCfm / VENT_K) ** 2 * 10) / 10).toBe(s.pressurePa);
  });
  it("goes below zero only when flipped", () => {
    const b = layoutBalance(row("flipped"));
    expect(b.pa).toBeLessThan(0);
    expect(b.unfiltered).toBe(40);
    expect(pressureColumn(b.pa).negative).toBe(true);
    for (const id of ["as-built", "add-rear-fan"]) expect(pressureColumn(row(id).pressurePa).negative).toBe(false);
  });
});

describe("seam ticks", () => {
  const size = { width: map.width, height: map.height };
  const cx = map.width / 2;
  const cy = map.height / 2;
  const outward = (t: { x1: number; y1: number; x2: number; y2: number }) =>
    Math.hypot(t.x2 - cx, t.y2 - cy) > Math.hypot(t.x1 - cx, t.y1 - cy);
  it("point out on every as-built step with air, and nowhere without", () => {
    for (const s of trace) {
      const ticks = seamTicks(size, s.pressurePa, s.unfilteredIntakeCfm);
      expect(ticks.length > 0).toBe(s.intakeCfm > 0);
      expect(ticks.every((t) => !t.inward && outward(t))).toBe(true);
    }
  });
  it("point in only for flipped", () => {
    for (const r of rows) {
      const ticks = seamTicks(size, r.pressurePa, r.unfilteredInCfm);
      expect(ticks.every((t) => t.inward === (r.id === "flipped"))).toBe(true);
      expect(ticks.every((t) => outward(t) !== (r.id === "flipped"))).toBe(true);
    }
  });
});

describe("TowerView with the figures", () => {
  const draw = (props: object) => renderToStaticMarkup(createElement(TowerView, { anatomy: map, ...props }));
  const labels = (svg: string, cls: string) =>
    [...svg.matchAll(new RegExp(`data-${cls}="([^"]+)"[^>]*>([^<]*)<`, "g"))].map((m) => [m[1], m[2]]);
  it("writes the trace's five flows and its pressure on every step", () => {
    for (const s of trace) {
      const svg = draw({
        banks: banksOf(s),
        exits: { rear: s.rearVentCfm, slot: s.slotVentCfm, fanOut: 0 },
        pressurePa: s.pressurePa,
        unfilteredCfm: s.unfilteredIntakeCfm,
      });
      const drawn = Object.fromEntries(labels(svg, "cfm"));
      const want = {
        "fans-front": s.frontCfm, "fans-bottom": s.bottomCfm, "fans-top": s.topCfm,
        "rear-vent": s.rearVentCfm, "slot-vent": s.slotVentCfm,
      };
      for (const [id, cfm] of Object.entries(want)) expect(drawn[id]).toBe(cfm > 0 ? `${cfm} CFM` : undefined);
      expect(/data-pa="true"[^>]*>([^<]*)</.exec(svg)?.[1]).toBe(`${s.pressurePa} Pa`);
    }
  });
  it("shows the unfiltered air for flipped only", () => {
    for (const r of rows) {
      const b = layoutBalance(r);
      const svg = draw({ banks: b.banks, exits: b, pressurePa: b.pa, unfilteredCfm: b.unfiltered, layout: b.layout });
      expect(svg.includes("40 CFM unfiltered")).toBe(r.id === "flipped");
      expect(svg.includes('data-inward="true"')).toBe(r.id === "flipped");
      expect(svg.includes("every fan blows in")).toBe(r.id !== "flipped");
    }
  });
});
