// The overlay as drawn (DCI-346): the tags, the totals and the ruler in the
// markup BoardView produces from the served ledgers and traces.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BoardView } from "./components/BoardView";
import type { StepLike } from "./ledgerWires";
import anatomyJson from "./fixtures/anatomy.json";
import frameJson from "./fixtures/frame.json";
import silentJson from "./fixtures/silent.json";
import type { BoardAnatomy, LedgerLine } from "./types";

const anatomy = anatomyJson as unknown as BoardAnatomy;
type Fixture = { frameLedger: LedgerLine[]; stopLedger: LedgerLine[]; trace: StepLike[] };
const happy = frameJson as unknown as Fixture;
const silent = silentJson as unknown as Fixture;

function draw(f: Fixture, phase: string, placeTrace?: StepLike[]) {
  const cursor = f.trace.findIndex((s) => s.phase === phase);
  return renderToStaticMarkup(
    createElement(BoardView, {
      anatomy,
      active: new Set(f.trace[cursor].activeRegions),
      frameLedger: f.frameLedger,
      stopLedger: f.stopLedger,
      trace: f.trace,
      cursor,
      placeTrace,
      travelMmPerMs: 2,
    }),
  );
}
const tags = (svg: string) =>
  [...svg.matchAll(/data-ledger-tag="([a-z]+)" data-state="(bright|dim)"/g)].map((m) => `${m[1]}:${m[2]}`);

describe("the ledgers on the board", () => {
  it("draws one tag per ledger line", () => {
    expect(tags(draw(happy, "idle"))).toEqual([
      "capture:dim", "ingest:dim", "preprocess:dim", "infer:dim", "render:dim", "display:dim",
      "window:dim", "decide:dim", "output:dim", "actuate:dim",
    ]);
  });
  it("at display the frame tags are bright, the stop tags dim, and no ruler is drawn", () => {
    const svg = draw(happy, "display");
    expect(tags(svg).filter((t) => t.endsWith(":bright")).length).toBe(6);
    expect(svg).toContain("46 of 46 ms to the display glass");
    expect(svg).toContain("stop path not started, 42 ms when it runs");
    expect(svg).not.toContain("travel-ruler");
  });
  it("at safe the ruler reads 84 mm with 60 hatched", () => {
    const svg = draw(happy, "safe");
    expect(svg).toContain('data-mm="84" data-wait-mm="60"');
    expect(svg).toContain("42 of 42 ms to torque off");
    expect(svg).toContain("a hand can come 84 mm closer before torque is off");
    expect(svg).toContain("illustrative approach speed, 2 mm per ms");
  });
  it("at detect the ruler reads 60 of 84 mm", () => {
    expect(draw(happy, "detect")).toContain("a hand can come 60 of 84 mm closer so far");
  });
  it("on the scenario the ruler ends at 80 mm and the frame still sums to 46", () => {
    const svg = draw(silent, "display", happy.trace);
    expect(svg).toContain('data-mm="80" data-wait-mm="60"');
    expect(svg).toContain("46 of 46 ms to the display glass");
    expect(svg).toContain("40 of 40 ms to torque off");
    expect(tags(svg).length).toBe(8);
  });
  it("without the approach speed the tags draw and the ruler does not", () => {
    const svg = renderToStaticMarkup(
      createElement(BoardView, { anatomy, frameLedger: happy.frameLedger, stopLedger: happy.stopLedger, trace: happy.trace, cursor: 10 }),
    );
    expect(tags(svg).length).toBe(10);
    expect(svg).not.toContain("travel-ruler");
  });
});
