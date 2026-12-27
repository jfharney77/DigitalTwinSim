// With none of the ledger props the map draws exactly as it did before them
// (DCI-346). The snapshot was recorded from the earlier component, so a
// change here is a change to the anatomy page's drawing.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BoardView } from "./components/BoardView";
import anatomy from "./fixtures/anatomy.json";
import type { BoardAnatomy } from "./types";

const map = anatomy as unknown as BoardAnatomy;

describe("BoardView with no ledger props", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(BoardView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit, hung and selected drawing is unchanged", () => {
    const svg = renderToStaticMarkup(
      createElement(BoardView, {
        anatomy: map,
        active: new Set(["fsi", "smcu", "safe-stop", "power"]),
        hung: new Set(["ccplex", "gpu"]),
        selected: "fsi",
      }),
    );
    expect(svg).toMatchSnapshot();
  });
});
