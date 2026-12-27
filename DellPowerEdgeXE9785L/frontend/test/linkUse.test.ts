// DCI-166: the traffic patterns on the mesh. The fixtures are kept equal to the
// backend by backend/tests/test_patterns.py; the two SVG snapshots are the
// map as NodeView drew it before the patterns existed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { JOB_COLOURS, arrows, linkJobs, patternCaption, visibleSpan } from "../src/linkUse.ts";
import type { TenantSplit, TrafficPattern } from "../src/types.ts";
import { fixture, loadRenderer } from "./renderNodeView.mjs";

const anatomy = fixture("anatomy");
const patterns = fixture("patterns") as TrafficPattern[];
const render = await loadRenderer();
const snapshot = (name: string) =>
  readFileSync(new URL(`./fixtures/${name}.svg`, import.meta.url), "utf8").trimEnd();
const useMap = (p: TrafficPattern) => new Map(p.uses.map((u) => [u.linkId, u]));
const count = (svg: string, needle: string) => svg.split(needle).length - 1;

test("with no pattern the SVG is byte-identical to the map without the feature", () => {
  assert.equal(render({ anatomy }), snapshot("nodeview-untrained"));
  assert.equal(render({ anatomy, meshLive: true }), snapshot("nodeview-meshed"));
  assert.equal(render({ anatomy, meshLive: true, linkUse: undefined }), snapshot("nodeview-meshed"));
});

test("each pattern lights its links and draws one arrowhead per direction", () => {
  const want: Record<string, [number, number]> = {
    pair: [1, 2],
    ring: [8, 8],
    "three-rings": [24, 48],
    "seven-rings": [28, 56],
  };
  for (const p of patterns) {
    const svg = render({ anatomy, meshLive: true, linkUse: useMap(p) });
    const [links, heads] = want[p.id];
    assert.equal(count(svg, 'data-used="true"'), links, p.id);
    assert.equal(count(svg, 'data-used="false"'), 28 - links, p.id);
    assert.equal(count(svg, 'class="arrowhead"'), heads, p.id);
  }
});

test("arrowheads sit clear of both blocks and point the way the data goes", () => {
  const boxes = new Map(anatomy.regions.map((r: { id: string }) => [r.id, r]));
  for (const l of anatomy.links) {
    const a = boxes.get(l.a) as { x: number; y: number; w: number; h: number };
    const b = boxes.get(l.b) as typeof a;
    const [from, to] = visibleSpan(a, b);
    assert.ok(from > 0 && from < to && to < 1, l.id);
    const [fwd, back] = arrows(a, b, true, true);
    for (const head of [fwd, back])
      for (const box of [a, b])
        assert.ok(
          head.x < box.x || head.x > box.x + box.w || head.y < box.y || head.y > box.y + box.h,
          l.id,
        );
    assert.ok(Math.abs(back.angle - fwd.angle - 180) < 1e-9, l.id);
  }
});

test("the caption is built from the pattern and the engine's two figures", () => {
  const text = (id: string) =>
    patternCaption(patterns.find((p) => p.id === id)!, 28, 153.6, 1075.2);
  assert.equal(text("ring"), "One ring: 8 of 28 links, each GPU sends on 1 of 7 (76.8 of 537.6 GB/s each way).");
  assert.equal(
    text("pair"),
    "One pair: 1 of 28 links, each of the two talking GPUs sends on 1 of 7 (76.8 of 537.6 GB/s each way).",
  );
  assert.match(text("seven-rings"), /28 of 28 links, each GPU sends on 7 of 7 \(537\.6 of 537\.6/);
  assert.match(text("three-rings"), /24 of 28 links, each GPU sends on 6 of 7 \(460\.8 of/);
});

test("a split tints each job's links and fades the ones between jobs", () => {
  const want: Record<string, number[]> = {
    "8": [28],
    "4+4": [6, 6],
    "4+2+2": [6, 1, 1],
    "2+2+2+2": [1, 1, 1, 1],
  };
  for (const s of fixture("splits") as TenantSplit[]) {
    const svg = render({ anatomy, meshLive: true, linkJob: linkJobs(s, anatomy.links) });
    const owned = want[s.label];
    owned.forEach((links, i) => {
      assert.equal(count(svg, `data-job="${i}"`), links, s.label);
      assert.equal(count(svg, `stroke="${JOB_COLOURS[i]}"`), links, s.label);
    });
    assert.equal(count(svg, 'data-job="idle"'), 28 - owned.reduce((a, b) => a + b), s.label);
    assert.equal(count(svg, 'class="arrowhead"'), 0, s.label);
  }
});
