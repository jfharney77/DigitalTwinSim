// The one-idea map's layout: the same text fit as the backend's checks, and
// lines that meet the edges of the blocks they join.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { SIGNS, cellMarks, fit, layoutBar, layoutLines, layoutRegions } from "../src/components/ideatwin/layout.ts";
import { hashFor, picksFromHash, stepFromHash } from "../src/components/ideatwin/hash.ts";
import type { IdeaAnatomy, IdeaLine, IdeaRegion, IdeaWhatIf } from "../src/components/ideatwin/types.ts";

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

test("every tone has a sign of its own beside its colour", () => {
  const shown = (["on", "second", "good", "warn", "off"] as const).map((t) => SIGNS[t]);
  assert.equal(new Set(shown.map((s) => s.glyph)).size, 5);
  assert.equal(new Set(shown.map((s) => s.dash)).size, 5);
  // The shared flow animation moves a dash by 9 units; a pattern that does not divide it would jump.
  for (const { dash } of shown.slice(0, 4)) {
    const period = dash.split(" ").reduce((sum, d) => sum + Number(d), 0);
    assert.ok(Math.abs(9 / period - Math.round(9 / period)) < 1e-9, dash);
  }
  const cell = (tone: "on" | "second" | "good" | "warn") => cellMarks([{ x: 0, y: 0, w: 1, h: 1, tone }]);
  assert.equal(new Set([cell("on"), cell("second"), cell("good"), cell("warn")]).size, 4);
});

const asked = {
  knobs: [{ id: "a", label: "A", options: ["x", "y"], default: 1 }, { id: "b", label: "B", options: ["x", "y"], default: 0 }],
  cells: ["0-0", "0-1", "1-0", "1-1"].map((key) => ({ key })),
} as unknown as IdeaWhatIf;

test("what-if choices are kept in the address and read back", () => {
  const steps = [{ phase: "setup" }, { phase: "act" }, { phase: "act" }];
  const to = hashFor(2, [0, 1], asked)!;
  assert.deepEqual(picksFromHash(to, asked), [0, 1]);
  assert.equal(stepFromHash(to, steps), 2);
  assert.equal(hashFor(2, [1, 0], asked), null, "the choices the page came with are not written");
  assert.deepEqual(picksFromHash("#if=1-1", asked), [1, 1]);
  for (const bad of ["#if=7-0", "#if=1", "#if=", "#step=1", "#if=0-1x", ""]) assert.equal(picksFromHash(bad, asked), null, bad);
  assert.equal(stepFromHash("#step=99", steps), 2);
  assert.equal(stepFromHash("#phase=act", steps), 1);
  assert.equal(stepFromHash("#anatomy", steps), null);
});

test("a bar stacks its parts from the foot, and a limit sits at its own share of the height", () => {
  const region = { id: "bar", kind: "k", label: "Bar", x: 10, y: 5, w: 17, h: 45, description: "", parent: null, gauge: "none" as const, grid: [] };
  const made = layoutBar(region, {
    regionId: "bar",
    parts: [{ tone: "on", share: 0.5, label: "half" }, { tone: "warn", share: 0.25, label: "" }],
    marks: [{ at: 0.6, label: "to here" }],
    outlines: [{ start: 0.75, share: 0.2, label: "no room" }],
  });
  const { frame, parts, marks, outlines } = made;
  const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);
  near(parts[0].y + parts[0].h, frame.y + frame.h);
  near(parts[1].y + parts[1].h, parts[0].y);
  near(outlines[0].y + outlines[0].h, parts[1].y);
  near(marks[0].y, frame.y + frame.h * 0.4);
  assert.ok(marks[0].y > parts[1].y && marks[0].y < parts[0].y, "the second part crosses the limit and the first does not");
  assert.ok(frame.y >= region.y && frame.y + frame.h <= region.y + region.h);
  assert.equal(parts[1].label.length, 0);
  assert.equal(marks[0].label.map((r) => r.text).join(" "), "to here");
});
