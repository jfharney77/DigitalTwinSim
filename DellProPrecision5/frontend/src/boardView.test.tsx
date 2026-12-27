// With none of the new props the map draws exactly as it did before them. The
// snapshot was recorded from the earlier component, so a change here is a
// change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BoardView } from "./components/BoardView";
import anatomy from "./fixtures/anatomy.json";
import type { LaptopAnatomy } from "./types";

const map = anatomy as unknown as LaptopAnatomy;

describe("BoardView with no new props", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(BoardView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit and selected drawing is unchanged", () => {
    const svg = renderToStaticMarkup(createElement(BoardView, { anatomy: map, active: new Set(["soc", "lpcamm2"]), selected: "soc", memoryOut: true }));
    expect(svg).toMatchSnapshot();
  });
});
