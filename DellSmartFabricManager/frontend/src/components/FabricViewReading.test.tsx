import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import saved from "../fixtures/map.json";
import type { FabricAnatomy, IntentState, LinkState, MapNotes } from "../types";
import { FabricView } from "./FabricView";

// DCI-351's acceptance criteria, counted on the SVG FabricView draws with the
// `reading` prop, for every step of the default trace.

const fixture = saved as unknown as {
  anatomy: FabricAnatomy;
  trace: IntentState[];
  drift: { links: LinkState[]; portLink: string; portState: "up" | "flapping" | "shut" }[];
};

const NOTES: MapNotes = {
  staleTag: "TAG",
  staleDetail: "detail",
  ghost: "ghost {leaf} {leafPort} {readSpine} {readPort}",
  unverified: "unverified {leaf} {leafPort} {spine} {port}",
  notch: "notch {spine} {port} {leaf}",
  haloKnown: "known {leaf} {spine}",
  haloUnknown: "unknown {leaf} {spine}",
  haloPortDown: "down {leaf} {spine}",
  hint: "",
};

const draw = (s: IntentState) =>
  renderToStaticMarkup(
    <FabricView
      anatomy={fixture.anatomy}
      active={new Set(s.activeRegions)}
      links={s.links}
      reading={{ status: s.validationStatus, notes: NOTES }}
    />,
  );
const count = (svg: string, needle: string) => svg.split(needle).length - 1;
const svgs = fixture.trace.map(draw);

describe("FabricView with the reading prop", () => {
  it("draws two ghosts on the recable step and none anywhere else", () => {
    expect(svgs.map((s) => count(s, 'class="link-ghost"'))).toEqual([0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0]);
    expect(svgs[6]).toContain("ghost leaf 3 Eth1/2 spine 1 Eth1/4");
    expect(svgs[6]).toContain("ghost leaf 4 Eth1/1 spine 2 Eth1/3");
    expect(svgs[6]).toContain("unverified leaf 3 Eth1/2 spine 2 Eth1/3");
    expect(svgs[6]).toContain("unverified leaf 4 Eth1/1 spine 1 Eth1/4");
  });

  it("draws the moved cables grey, and red only on the validate step", () => {
    expect(svgs.map((s) => count(s, 'class="link-unverified"'))).toEqual([0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0]);
    expect(svgs.map((s) => count(s, 'class="link-mismatch"'))).toEqual([0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0]);
  });

  it("rings as many leaves as the step's leavesOneFailureFromIsolation", () => {
    expect(svgs.map((s) => count(s, 'data-leaf="leaf-') - 8)).toEqual(
      fixture.trace.map((s) => s.leavesOneFailureFromIsolation),
    );
    // Dashed (not yet known to the manager) on the five steps before a reading.
    expect(svgs.map((s) => count(s, "leaf-halo-unknown"))).toEqual([2, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0]);
    expect(svgs[0]).toContain("unknown leaf 3 spine 1");
    expect(svgs[5]).toContain("known leaf 4 spine 2");
  });

  it("shows the stale tag exactly while validationStatus is stale", () => {
    expect(svgs.map((s) => count(s, 'class="reading-stale-tag"'))).toEqual(
      fixture.trace.map((s) => (s.validationStatus === "stale" ? 1 : 0)),
    );
    expect(fixture.trace.map((s) => s.validationStatus).indexOf("stale")).toBe(6);
  });

  it("puts a blueprint tick on all eight spine ports on every step", () => {
    expect(svgs.map((s) => count(s, 'class="blueprint-notch"'))).toEqual(Array(11).fill(8));
    expect(svgs[0]).toContain("notch spine 2 Eth1/3 leaf 3");
  });

  it("rings leaf 2 in the hand-fix scenario while its uplink port is shut", () => {
    const svg = (d: (typeof fixture.drift)[number]) =>
      renderToStaticMarkup(
        <FabricView
          anatomy={fixture.anatomy}
          links={d.links}
          port={{ link: d.portLink, state: d.portState }}
          reading={{ status: null, notes: NOTES }}
        />,
      );
    for (const d of fixture.drift) {
      const s = svg(d);
      expect(count(s, 'class="leaf-halo"')).toBe(d.portState === "shut" ? 1 : 0);
      if (d.portState === "shut") expect(s).toContain("down leaf 2 spine 2");
      expect(count(s, "link-ghost")).toBe(0);
    }
  });

  it("says in the accessible name what the marks show", () => {
    expect(svgs[0]).toContain("leaf 3 and leaf 4 have every usable uplink on one spine, which the manager has not read yet");
    expect(svgs[6]).toContain("2 cables have moved since the manager read them");
    expect(svgs[6]).toContain("The validation reading is stale");
    expect(svgs[8]).not.toContain("usable uplink");
  });
});
