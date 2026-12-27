// With none of the new props the map draws exactly as it did before them. The
// snapshot was recorded from the earlier component, so a change here is a
// change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { TowerView } from "./components/TowerView";
import anatomy from "./fixtures/anatomy.json";
import clog from "./fixtures/clog.json";
import type { TowerAnatomy } from "./types";

const map = anatomy as unknown as TowerAnatomy;

describe("TowerView with no new props", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(TowerView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit and selected drawing is unchanged", () => {
    const svg = renderToStaticMarkup(createElement(TowerView, { anatomy: map, active: new Set(["fans-front", "fans-top", "rear-vent"]), selected: "gpu", flow: 0.6 }));
    expect(svg).toMatchSnapshot();
  });
});

describe("TowerView with a dirty filter", () => {
  const draw = (phase: string) => {
    const step = clog.find((s) => s.phase === phase)!;
    return renderToStaticMarkup(createElement(TowerView, {
      anatomy: map,
      clogged: step.filterLostPercent as unknown as Record<string, number>,
      banks: [{ id: "fans-bottom", cfm: step.bottomCfm }],
    }));
  };
  const strokes = (svg: string) => (svg.split('class="filter-hatch"')[1]?.split("</path>")[0].match(/M/g) ?? []).length;
  it("hatches only the clogged filter, more densely the more is lost", () => {
    expect(draw("clean")).not.toContain("filter-hatch");
    expect(draw("cleaned")).not.toContain("filter-hatch");
    expect(draw("half")).toContain('data-clogged="filter-bottom"');
    expect(draw("half")).toContain("50% lost");
    expect(strokes(draw("half"))).toBeGreaterThan(strokes(draw("quarter")));
  });
  it("the floor bank's arrow thins", () => {
    const width = (svg: string) => Number(svg.match(/<line [^>]*stroke-width="([\d.]+)"/)![1]);
    expect(width(draw("half"))).toBeLessThan(width(draw("quarter")));
    expect(width(draw("quarter"))).toBeLessThan(width(draw("clean")));
  });
});
