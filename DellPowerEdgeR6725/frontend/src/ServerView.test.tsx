// With no `verdict` prop the map draws exactly as it did before DCI-296. The
// snapshot was recorded from the earlier component (the file at the commit
// before the verdict layers), so a change here is a change to the anatomy and
// tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ServerView } from "./components/ServerView";
import anatomy from "./fixtures/anatomy.json";
import type { ServerAnatomy } from "./types";

const map = anatomy as unknown as ServerAnatomy;
const tubes = new Set(map.regions.filter((r) => r.kind === "coolant").map((r) => r.id));

describe("ServerView with no verdict prop", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(ServerView, { anatomy: map }))).toMatchSnapshot();
  });
  it("a liquid step is unchanged", () => {
    const svg = renderToStaticMarkup(
      createElement(ServerView, { anatomy: map, active: new Set(["cpu1", "cpu2"]), selected: "cpu1", liquid: true, airShare: 0.4 }),
    );
    expect(svg).toMatchSnapshot();
  });
  it("an air order with the tube route absent is unchanged", () => {
    const svg = renderToStaticMarkup(createElement(ServerView, { anatomy: map, absent: tubes, airShare: 1 }));
    expect(svg).toMatchSnapshot();
  });
  it("a tour camera is unchanged", () => {
    const svg = renderToStaticMarkup(
      createElement(ServerView, {
        anatomy: map,
        camera: { x: 0, y: 10, w: 50, h: 31 },
        regionLook: () => ({ opacity: 0.5, dx: 1, dy: 2 }),
      }),
    );
    expect(svg).toMatchSnapshot();
  });
});
