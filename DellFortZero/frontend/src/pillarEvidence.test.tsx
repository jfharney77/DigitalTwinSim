// The overlays as drawn (DCI-341): what PillarView's markup carries at the
// steps the spec names.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PillarView } from "./components/PillarView";
import type { StepLike } from "./leaseGlyphs";
import anatomyJson from "./fixtures/anatomy.json";
import accessJson from "./fixtures/access.json";
import type { ZeroTrustMap } from "./types";

const anatomy = anatomyJson as unknown as ZeroTrustMap;
const trace = (accessJson as unknown as { trace: (StepLike & { phase: string })[] }).trace;

function draw(phase: string) {
  const cursor = trace.findIndex((s) => s.phase === phase);
  return renderToStaticMarkup(
    createElement(PillarView, {
      anatomy,
      active: new Set(trace[cursor].activeRegions),
      breached: phase === "breach" || phase === "contained",
      trace,
      cursor,
    }),
  );
}
const count = (svg: string, needle: string) => svg.split(needle).length - 1;

describe("the evidence on the map", () => {
  it("at context: 72 %, hollow, network and visibility on the top notch, no lease bar", () => {
    const svg = draw("context");
    expect(svg).toContain('aria-label="Confidence 72 %, nothing reachable"');
    expect(svg).toContain('data-score="72" data-reachable="0"');
    expect(svg).toContain("72 network, visibility");
    expect(svg).toContain("72% confident · nothing reachable");
    expect(svg).toContain('stroke-dasharray="0.5 0.4"');
    expect(svg).not.toContain("lease-bar");
  });
  it("at monitor: four 40 % lease bars with 25 ticks each", () => {
    const svg = draw("monitor");
    expect(count(svg, 'class="lease-bar"')).toBe(4);
    expect(count(svg, 'data-fraction="0.4" data-ticks="25"')).toBe(4);
    expect(svg).toContain("Lease 120 of 300 seconds, 25 checks so far, one every 7.2 seconds");
    expect(svg).toContain("the grant: 120 of 300 s left · 25 checks");
    expect(svg).toContain("86% confident · 1 resource reachable");
    expect(svg).toContain("confidence-ruled");
  });
  it("at expire: the bars are gone and the strip is empty", () => {
    const svg = draw("expire");
    expect(svg).not.toContain("lease-bar");
    expect(svg).not.toContain("confidence-notch");
    expect(svg).toContain('data-score="0" data-reachable="0"');
  });
  it("at breach: the network pillar carries the badge, and no line is added", () => {
    const svg = draw("breach");
    expect(svg).toContain('aria-label="Intruder inside, 0 reachable"');
    const badge = svg.slice(svg.indexOf('class="breach-badge"'));
    expect(badge.slice(0, badge.indexOf("</g>"))).not.toContain("<line");
    expect(draw("contained")).toContain("breach-badge");
    expect(draw("context")).not.toContain("breach-badge");
  });
});
