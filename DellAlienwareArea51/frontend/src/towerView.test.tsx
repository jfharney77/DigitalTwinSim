// With none of the new props the map draws exactly as it did before them. The
// snapshot was recorded from the earlier component, so a change here is a
// change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { TowerView } from "./components/TowerView";
import anatomy from "./fixtures/anatomy.json";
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
