// With no trace the map draws exactly as it did before the overlays
// (DCI-341). The snapshot was recorded from the earlier component, so a
// change here is a change to the anatomy page's and the tour's drawing.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PillarView } from "./components/PillarView";
import anatomy from "./fixtures/anatomy.json";
import type { ZeroTrustMap } from "./types";

const map = anatomy as unknown as ZeroTrustMap;

describe("PillarView with no trace", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(PillarView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit, selected and breached drawing is unchanged", () => {
    const svg = renderToStaticMarkup(
      createElement(PillarView, {
        anatomy: map,
        active: new Set(["network", "visibility", "policy"]),
        selected: "network",
        breached: true,
      }),
    );
    expect(svg).toMatchSnapshot();
  });
});
