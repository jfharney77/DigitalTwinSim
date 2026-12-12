// The still arrowhead flow lines wear under reduced motion (DCI-115): one
// marker in the page, whatever the number of maps, never display:none.
import { describe, expect, it } from "vitest";
import { ensureFlowArrowDefs, FLOW_ARROW_ID } from "../../src/styles/flowArrow";
import { readFileSync } from "node:fs";
import { join } from "node:path";

describe("ensureFlowArrowDefs", () => {
  it("adds one marker however often it is called", () => {
    ensureFlowArrowDefs();
    ensureFlowArrowDefs();
    const markers = document.querySelectorAll(`marker#${FLOW_ARROW_ID}`);
    expect(markers.length).toBe(1);
    const host = markers[0].closest("svg")!;
    expect(host.getAttribute("aria-hidden")).toBe("true");
    expect(host.getAttribute("style") ?? "").not.toMatch(/display\s*:\s*none/);
    expect(markers[0].querySelector("path")!.getAttribute("fill")).toBe("context-stroke");
  });

  it("is the marker motion.css points flow lines at under reduced motion", () => {
    const css = readFileSync(join(__dirname, "../../src/styles/motion.css"), "utf8");
    const reduced = css.slice(css.indexOf("@media (prefers-reduced-motion: reduce)"));
    expect(reduced).toContain(`marker-end: url(#${FLOW_ARROW_ID})`);
    expect(css.slice(0, css.indexOf("@media"))).not.toContain("marker-end");
  });
});
