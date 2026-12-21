import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { envelopeChart, fanChart, linear, logarithmic, path, rateCell, rateText, spread } from "./charts";
// Saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import fanJson from "./fixtures/fancurves.json";
import supplyJson from "./fixtures/supply.json";
import type { FanCurveResponse, SupplyResponse } from "./types";

const fans = fanJson as unknown as FanCurveResponse;
const supply = supplyJson as unknown as SupplyResponse;
const BOX = { x: 100, y: 10, w: 400, h: 200 };
const option = (id: string) => supply.options.find((o) => o.id === id)!;

describe("scales", () => {
  it("map the ends of the range to the ends of the box", () => {
    const lin = linear(0, 25, 100, 500);
    expect([lin(0), lin(12.5), lin(25)]).toEqual([100, 300, 500]);
    const log = logarithmic(0.1, 100, 0, 300);
    expect([log(0.1), log(1), log(10), log(100)].map(Math.round)).toEqual([0, 100, 200, 300]);
    expect(path([{ x: 1, y: 2 }, { x: 3.04, y: 4.06 }])).toBe("M1 2 L3 4.1");
  });
  it("spread labels without changing their order or leaving the box", () => {
    const ys = spread([50, 52, 53, 120], 11, 10, 200);
    expect(ys).toEqual([50, 61, 72, 120]);
    const squeezed = spread([195, 196, 199], 11, 10, 200);
    expect(squeezed).toEqual([178, 189, 200]);
  });
});

describe("the fan chart", () => {
  const chart = fanChart(fans.curves, fans.ventCurve, BOX);
  it("draws one falling line per filter state and one rising vent line", () => {
    expect(chart.curves.map((c) => c.loading)).toEqual([0, 1, 3, 6, 10]);
    expect(chart.maxCfm).toBe(500);
    expect(chart.vent.d.startsWith(`M${BOX.x} ${BOX.y + BOX.h}`)).toBe(true);
    for (const c of chart.curves) expect(c.d.startsWith("M100 ")).toBe(true);
  });
  it("puts each dot where its fan line meets the vent line", () => {
    // Q = K sqrt(p) at the operating point, in chart coordinates.
    const sx = linear(0, chart.maxPa, BOX.x, BOX.x + BOX.w);
    const sy = linear(0, chart.maxCfm, BOX.y + BOX.h, BOX.y);
    fans.curves.forEach((c, i) => {
      const onVent = fans.ventK * Math.sqrt(c.operating.pressurePa);
      expect(Math.abs(onVent - c.operating.cfm)).toBeLessThan(0.5);
      expect(chart.curves[i].dot.x).toBeCloseTo(sx(c.operating.pressurePa), 6);
      expect(chart.curves[i].dot.y).toBeCloseTo(sy(c.operating.cfm), 6);
    });
    // A dirtier filter settles further down and to the left.
    const xs = chart.curves.map((c) => c.dot.x);
    const ys = chart.curves.map((c) => c.dot.y);
    expect([...xs].sort((a, b) => b - a)).toEqual(xs);
    expect([...ys].sort((a, b) => a - b)).toEqual(ys);
  });
  it("keeps the five names apart and inside the box", () => {
    const ys = chart.curves.map((c) => c.label.y);
    for (let i = 1; i < ys.length; i++) expect(ys[i] - ys[i - 1]).toBeGreaterThanOrEqual(11);
    expect(Math.min(...ys)).toBeGreaterThanOrEqual(BOX.y);
    expect(Math.max(...ys)).toBeLessThanOrEqual(BOX.y + BOX.h);
    expect(chart.curves[1].label.label).toBe("Clean filter, 274 CFM");
  });
});

describe("the envelope chart", () => {
  it("says whether the card's ceiling crosses what the supply tolerates", () => {
    expect(envelopeChart(option("gold-850").envelope, BOX).crosses).toBe(true);
    expect(envelopeChart(option("reference-1000").envelope, BOX).crosses).toBe(false);
    expect(envelopeChart(option("platinum-1500").envelope, BOX).crosses).toBe(false);
  });
  it("starts the tolerance line where it enters the top of the chart", () => {
    const chart = envelopeChart(option("gold-850").envelope, BOX);
    const first = chart.tolerance.split(" L")[0].slice(1).split(" ").map(Number);
    expect(first[1]).toBe(BOX.y);
    expect(first[0]).toBeGreaterThan(BOX.x);
    expect(chart.tolerance.split("L").length).toBeLessThan(option("gold-850").envelope.tolerance.length);
  });
  it("keeps every mark inside the box and the two end labels apart", () => {
    for (const o of supply.options) {
      const chart = envelopeChart(o.envelope, BOX);
      for (const d of chart.dots) {
        expect(d.x).toBeGreaterThanOrEqual(BOX.x);
        expect(d.x).toBeLessThanOrEqual(BOX.x + BOX.w);
        expect(d.y).toBeGreaterThanOrEqual(BOX.y);
        expect(d.y).toBeLessThanOrEqual(BOX.y + BOX.h);
      }
      expect(Math.abs(chart.toleranceLabel.y - chart.cardLabel.y)).toBeGreaterThanOrEqual(12);
      expect(chart.intel.map((m) => m.label)).toEqual(["120%", "160%", "180%", "200%"]);
      expect(chart.dots.filter((d) => d.trips).length).toBe(o.envelope.sampledTrips);
    }
  });
});

describe("rates in words", () => {
  it("reads as a person would say it", () => {
    expect(rateText(0)).toBe("none");
    expect(rateText(26.7)).toBe("27 an hour");
    expect(rateText(2.08)).toBe("2.1 an hour");
    expect(rateText(0.152)).toBe("1 in 6.6 hours");
    expect(rateText(1.793e-4)).toBe("1 in 5,600 hours");
    expect(rateText(3.7e-5)).toBe("1 in 27,000 hours");
    expect(rateText(1e-9)).toBe("under 1 in 10 million hours");
  });
  it("fits a grid cell", () => {
    expect([0, 15000, 480, 27, 3.1, 0.19, 0.0004].map(rateCell)).toEqual(
      ["0", "15,000", "480", "27", "3.1", "0.19", "4e\u22124"],
    );
  });
  it("matches the figures the supply page leads with", () => {
    const row = option("gold-850").loads[0];
    expect(`${rateText(row.bestTripsPerHour)} to ${rateText(row.worstTripsPerHour)}`).toBe("2.1 an hour to 27 an hour");
    expect(option("reference-1000").loads.every((l) => l.worstTripsPerHour === 0)).toBe(true);
  });
});

describe("the pages' charts render", () => {
  it("as plain SVG paths with no NaN in them", () => {
    const fan = fanChart(fans.curves, fans.ventCurve, BOX);
    const env = envelopeChart(option("gold-850").envelope, BOX);
    const svg = renderToStaticMarkup(
      createElement("svg", null,
        ...fan.curves.map((c) => createElement("path", { key: c.loading, d: c.d })),
        createElement("path", { d: fan.vent.d }),
        createElement("path", { d: env.tolerance }),
        createElement("path", { d: env.cardLimit })),
    );
    expect(svg).not.toContain("NaN");
    expect(svg.match(/<path/g)!.length).toBe(8);
  });
});
