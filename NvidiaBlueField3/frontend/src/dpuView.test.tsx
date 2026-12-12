// With none of the new props the map draws exactly as it did before them. The
// snapshot was recorded from the earlier component, so a change here is a
// change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { DpuView } from "./components/DpuView";
import anatomy from "./fixtures/anatomy.json";
import type { DpuAnatomy } from "./types";

const map = anatomy as unknown as DpuAnatomy;

describe("DpuView with no new props", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(DpuView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit and selected drawing is unchanged", () => {
    const svg = renderToStaticMarkup(createElement(DpuView, { anatomy: map, active: new Set(["host-os", "pcie-link"]), selected: "arm-cores", hostile: true }));
    expect(svg).toMatchSnapshot();
  });
});
