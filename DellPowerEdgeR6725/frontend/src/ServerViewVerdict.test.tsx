// DCI-296: the four verdict layers on the map, rendered for saved orders.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ServerView } from "./components/ServerView";
import anatomy from "./fixtures/anatomy.json";
import orders from "./fixtures/orders.json";
import options from "./fixtures/options.json";
import type { Options, Order, ServerAnatomy } from "./types";
import { verdictGlyphs } from "./verdictGlyphs";

const map = anatomy as unknown as ServerAnatomy;
const OPTIONS = options as unknown as Options;
const SAVED = orders as unknown as Record<string, { order: Order; coldPlates: number[] }>;

function draw(id: string, step = 0) {
  const { order, coldPlates } = SAVED[id];
  const verdict = verdictGlyphs(order, {
    heatsinkLineW: OPTIONS.storeHeatsinkLineWatts,
    classMinC: OPTIONS.classes.find((c) => c.id === order.ashrae)!.minC,
    coldPlates: coldPlates[step],
  });
  return renderToStaticMarkup(
    createElement(ServerView, { anatomy: map, verdict, liquid: coldPlates[step] > 0 }),
  );
}
const count = (svg: string, cls: string) => svg.split(`class="${cls}`).length - 1;

describe("ServerView with a verdict", () => {
  it("the default order: dashed coolant, two bars past the line, a ruler, no tint", () => {
    const svg = draw("9755/10x25/A2");
    expect(count(svg, "coolant-path coolant-needed")).toBe(1);
    expect(svg).toContain("Dell&#x27;s table requires liquid here");
    expect(count(svg, "cpu-bar\"")).toBe(2);
    expect(count(svg, "cpu-bar-over")).toBe(2);
    expect(svg.split("260 W over the 240 W line").length - 1).toBeGreaterThanOrEqual(2);
    expect(count(svg, "inlet-ruler")).toBe(1);
    expect(svg).toContain("A2 room: 10 to 35 °C");
    expect(count(svg, "inlet-ceiling\"")).toBe(0);
    expect(count(svg, "inlet-gap")).toBe(0);
    expect(count(svg, "fan-tier")).toBe(0);
    expect(svg).toContain('viewBox="0 0 105 80.5"');
  });

  it("once the modules are fitted the path is the solid one", () => {
    const svg = draw("9755/10x25/A2", 1);
    expect(count(svg, "coolant-path\"")).toBe(1);
    expect(count(svg, "coolant-path coolant-needed")).toBe(0);
  });

  it("a ** cell: hatched gap, ceiling tick and the Silver tint with its letter", () => {
    const svg = draw("9845/10x25/A2");
    expect(count(svg, "inlet-gap")).toBe(1);
    expect(count(svg, "inlet-ceiling\"")).toBe(1);
    expect(svg).toContain("the room must stay at 30 °C or below");
    expect(count(svg, "fan-tier fan-tier-1")).toBe(1);
    expect(svg).toContain("V · HPR Silver fan");
    expect(count(svg, "coolant-path")).toBe(0);
  });

  it("the three fan tiers are three different tints", () => {
    const opacity = (id: string) => /class="fan-tier[^>]*>\s*<rect[^>]*fill-opacity="([0-9.]+)"/.exec(draw(id))![1];
    const seen = ["9335/10x25/A2", "9355/10x25/A2", "9845/8x25-a/A2"].map(opacity);
    expect(new Set(seen).size).toBe(3);
    expect(seen.map(Number)).toEqual([...seen.map(Number)].sort((a, b) => a - b));
    expect(draw("9335/10x25/A2")).toContain("S · STD fan");
    expect(draw("9845/8x25-a/A2")).toContain("P · HPR Platinum fan");
  });

  it("a processor under the line has no warning segment", () => {
    const svg = draw("9335/10x25/A2");
    expect(count(svg, "cpu-bar-over")).toBe(0);
    expect(svg).toContain("30 W under the 240 W line");
  });

  it("the marks join the diagram's description", () => {
    expect(draw("9845/10x25/A2")).toContain("Inlet ruler, 5 to 45 °C.");
  });
});
