// With none of the new props the map draws exactly as it did before them. The
// snapshot was recorded from the earlier component, so a change here is a
// change to the anatomy and tour drawings.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { VaultView } from "./components/VaultView";
import anatomy from "./fixtures/anatomy.json";
import type { SafeIdAnatomy } from "./types";

const map = anatomy as unknown as SafeIdAnatomy;

describe("VaultView with no new props", () => {
  it("anatomy page drawing is unchanged", () => {
    expect(renderToStaticMarkup(createElement(VaultView, { anatomy: map }))).toMatchSnapshot();
  });
  it("lit and selected drawing is unchanged", () => {
    const svg = renderToStaticMarkup(createElement(VaultView, { anatomy: map, active: new Set(["host-os", "usb-link"]), selected: "usb-link", compromised: true }));
    expect(svg).toMatchSnapshot();
  });
});
