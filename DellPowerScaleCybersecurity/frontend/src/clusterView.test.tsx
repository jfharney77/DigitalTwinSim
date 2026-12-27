// DCI-226: with no `incident` prop the map draws exactly as it did before the
// file-loss strip existed. The snapshot was recorded from the earlier
// component, so a change here is a change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ClusterView } from "./components/ClusterView";
import anatomy from "./fixtures/anatomy.json";
import type { PlatformAnatomy } from "./types";

const map = anatomy as unknown as PlatformAnatomy;
const access = {
  "user-3": ["share-finance", "share-home"],
  "user-4": ["share-finance", "share-home"],
};

describe("ClusterView without an incident", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(ClusterView, { anatomy: map }))).toMatchSnapshot();
  });
  it("tour drawing is unchanged", () => {
    const svg = renderToStaticMarkup(
      createElement(ClusterView, {
        anatomy: map,
        access,
        active: new Set(["user-3", "share-finance", "onefs"]),
        denied: new Set(["user-4"]),
        suspect: null,
        camera: { x: 0, y: 0, w: 70, h: 45 },
        regionLook: () => ({ opacity: 1, dx: 0, dy: 0 }),
      }),
    );
    expect(svg).toMatchSnapshot();
  });
});
