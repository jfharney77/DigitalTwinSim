// The one-idea map's layout: the same text fit as the backend's checks, and
// lines that meet the edges of the blocks they join.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fit, layoutLines, layoutRegions } from "../src/components/ideatwin/layout.ts";
import type { IdeaAnatomy, IdeaLine, IdeaRegion } from "../src/components/ideatwin/types.ts";

interface Case { text: string; w: number; h: number; biggest: number; smallest: number; size: number | null; rows: string[] | null }

test("text fits the same here as in twinkit/oneidea_checks.py", () => {
  const cases = JSON.parse(readFileSync(new URL("../../../twinkit/tests/idea_text_fit.json", import.meta.url), "utf8")) as Case[];
  assert.ok(cases.length >= 5);
  for (const c of cases) {
    const got = fit(c.text, c.w, c.h, c.biggest, c.smallest);
    assert.deepEqual(got?.rows ?? null, c.rows, c.text);
    if (c.size !== null) assert.ok(Math.abs(got!.size - c.size) < 1e-5, c.text);
  }
});

const region = (id: string, x: number, y: number, w = 10, h = 10, more: Partial<IdeaRegion> = {}): IdeaRegion => ({
  id, kind: "k", label: id, x, y, w, h, description: "", parent: null, gauge: "none", grid: [], ...more,
});
const map = (...regions: IdeaRegion[]) => ({ regions }) as unknown as IdeaAnatomy;
const line = (source: string, target: string): IdeaLine => ({ source, target, tone: "on", weight: 0.5, label: "", moving: true });

test("a line leaves one block's edge and its head touches the other's", () => {
  const [l] = layoutLines(map(region("a", 0, 0), region("b", 30, 0)), [line("a", "b")]);
  assert.deepEqual(l.points[0], [10, 5]);
  assert.deepEqual(l.head[0], [30, 5]);
  const [up] = layoutLines(map(region("a", 0, 30), region("b", 0, 0)), [line("a", "b")]);
  assert.deepEqual(up.head[0], [5, 10]);
});

test("two lines on one side share it out without crossing", () => {
  const made = layoutLines(map(region("a", 0, 0, 10, 30), region("b", 30, 0), region("c", 30, 20)), [line("a", "c"), line("a", "b")]);
  assert.ok(made[0].points[0][1] > made[1].points[0][1]);
});

test("a line to a block that is not on the map is left out", () => {
  assert.equal(layoutLines(map(region("a", 0, 0)), [line("a", "ghost")]).length, 0);
});

test("a gauge fills from the bottom, and a grid colours its cells in order", () => {
  const [tank, rack] = layoutRegions(map(region("tank", 0, 0, 10, 10, { gauge: "up" }), region("rack", 20, 0, 20, 20, { grid: [2, 2] })), [
    { regionId: "tank", tone: "on", text: "", fill: 0.25, cells: [] },
    { regionId: "rack", tone: "on", text: "", fill: null, cells: [{ tone: "good", count: 1 }, { tone: "off", count: 2 }] },
  ]);
  assert.deepEqual(tank.gauge, { x: 0, y: 7.5, w: 10, h: 2.5 });
  assert.deepEqual(rack.cells.map((c) => c.tone), ["good", "off", "off", null]);
});
