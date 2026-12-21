// The ledgers on the wires (DCI-346), pinned against the two traces the
// backend serves (fixtures written from GET /api/anatomy and GET /api/frame).
import { describe, expect, it } from "vitest";
import {
  brightMs,
  describeLedgers,
  ledgerTotal,
  pathOf,
  placeKey,
  placeLines,
  ranMs,
  rulerMm,
  stopPairs,
  tagPoint,
  tagStates,
  wireStages,
} from "./ledgerWires";
import type { StepLike } from "./ledgerWires";
import anatomyJson from "./fixtures/anatomy.json";
import frameJson from "./fixtures/frame.json";
import silentJson from "./fixtures/silent.json";
import type { BoardAnatomy, LedgerLine } from "./types";

const anatomy = anatomyJson as unknown as BoardAnatomy;
type Fixture = { frameLedger: LedgerLine[]; stopLedger: LedgerLine[]; trace: StepLike[] };
const happy = frameJson as unknown as Fixture;
const silent = silentJson as unknown as Fixture;

const frameLinks = anatomy.links.filter((l) => l.kind === "frame");
const machine = anatomy.regions.find((r) => r.kind === "actuator")!;
const stopLinks = stopPairs(anatomy.safetyActions, machine.id);
const framePath = pathOf(frameLinks);
const stopPath = pathOf(stopLinks);
const at = (f: Fixture, phase: string) => f.trace.findIndex((s) => s.phase === phase);
// The approach speed the backend serves on GET /api/heartbeat, kMmPerS / 1000.
const K = 2;

const places = (f: Fixture, ledger: LedgerLine[], path: string[], extra: StepLike[][] = []) =>
  Object.fromEntries(
    placeLines(ledger, path, [f.trace, ...extra]).map((p) => [p.line.id, p.place ? placeKey(p.place) : null]),
  );

describe("paths", () => {
  it("are read from the links and the safety actions", () => {
    expect(framePath).toEqual(["camera", "sensor-bridge", "connectx", "gpu", "dgpu", "display"]);
    expect(stopPath).toEqual(["fsi", "smcu", "safe-stop", "machine"]);
  });
  it("is empty when the pairs are not one chain", () => {
    expect(pathOf([])).toEqual([]);
    expect(pathOf([{ source: "a", target: "b" }, { source: "c", target: "d" }])).toEqual([]);
    expect(pathOf([{ source: "a", target: "b" }, { source: "a", target: "c" }])).toEqual([]);
  });
});

describe("placing the ledger lines", () => {
  it("puts every line of both ledgers somewhere, on the default trace", () => {
    expect(places(happy, happy.frameLedger, framePath)).toEqual({
      capture: "camera",
      ingest: "sensor-bridge>connectx",
      preprocess: "connectx>gpu",
      infer: "connectx>gpu",
      render: "gpu>dgpu",
      display: "dgpu>display",
    });
    expect(places(happy, happy.stopLedger, stopPath)).toEqual({
      window: "fsi>smcu",
      decide: "smcu>safe-stop",
      output: "smcu>safe-stop",
      actuate: "safe-stop>machine",
    });
  });
  it("gives two lines on one wire different slots", () => {
    const placed = placeLines(happy.stopLedger, stopPath, [happy.trace]);
    expect(placed.map((p) => p.slot)).toEqual([0, 0, 1, 0]);
    // The engine tags decide and output with the same phase, so they share a wire.
    expect(new Set(happy.stopLedger.filter((l) => l.id !== "window" && l.id !== "actuate").map((l) => l.phase)).size).toBe(1);
  });
  it("every stop wire carries a line and the tags sum to the ledgers", () => {
    const placed = placeLines(happy.stopLedger, stopPath, [happy.trace]);
    for (const link of stopLinks) expect(wireStages(placed, link).length).toBeGreaterThan(0);
    const ms = (ls: LedgerLine[]) => ls.reduce((s, l) => s + l.ms, 0);
    expect(ms(stopLinks.flatMap((l) => wireStages(placed, l)))).toBe(42);
    const framed = placeLines(happy.frameLedger, framePath, [happy.trace]);
    // Capture is done by the camera alone: on the part, not on a wire.
    expect(ms(frameLinks.flatMap((l) => wireStages(framed, l)))).toBe(46 - 8);
    expect(ledgerTotal(happy.frameLedger)).toBe(46);
    expect(ledgerTotal(happy.stopLedger)).toBe(42);
  });
  it("monitors and manages links carry nothing", () => {
    const placed = [
      ...placeLines(happy.frameLedger, framePath, [happy.trace]),
      ...placeLines(happy.stopLedger, stopPath, [happy.trace]),
    ];
    const frameKeys = new Set(frameLinks.map((l) => `${l.source}>${l.target}`));
    const stopKeys = new Set(stopLinks.map((l) => `${l.source}>${l.target}`));
    const others = anatomy.links.filter(
      (l) => (l.kind === "monitors" || l.kind === "manages") && !stopKeys.has(`${l.source}>${l.target}`) && !frameKeys.has(`${l.source}>${l.target}`),
    );
    expect(others.length).toBeGreaterThan(0);
    for (const l of others) expect(wireStages(placed, l)).toEqual([]);
  });
  it("places the scenario's own stop ledger, and its frame stages from the default trace", () => {
    expect(places(silent, silent.stopLedger, stopPath)).toEqual({
      lapse: "smcu>safe-stop",
      actuate: "safe-stop>machine",
    });
    // Alone, the scenario's trace has a step for one frame stage only.
    const alone = places(silent, silent.frameLedger, framePath);
    expect(Object.values(alone).filter((v) => v !== null)).toEqual(["dgpu>display"]);
    expect(places(silent, silent.frameLedger, framePath, [happy.trace])).toEqual(
      places(happy, happy.frameLedger, framePath),
    );
  });
});

describe("bright tags", () => {
  it("sum to the trace's glass-to-glass time at every frame step", () => {
    for (const phase of ["capture", "ingest", "preprocess", "infer", "render", "display"]) {
      const i = at(happy, phase);
      expect(brightMs(happy.frameLedger, ranMs(happy.trace, i, "glassToGlassMs"))).toBe(happy.trace[i].glassToGlassMs);
    }
  });
  it("at display: the frame is 46 and every stop tag is dim", () => {
    const i = at(happy, "display");
    expect(brightMs(happy.frameLedger, ranMs(happy.trace, i, "glassToGlassMs"))).toBe(46);
    expect(tagStates(happy.stopLedger, ranMs(happy.trace, i, "stopLatencyMs"))).toEqual([false, false, false, false]);
  });
  it("a frame stage that has run stays bright after the hang", () => {
    const i = at(happy, "safe");
    expect(happy.trace[i].glassToGlassMs).toBeLessThan(46);
    expect(brightMs(happy.frameLedger, ranMs(happy.trace, i, "glassToGlassMs"))).toBe(46);
  });
  it("on the stop path: window at detect, decide and output together at stop, all at safe", () => {
    const states = (phase: string) => tagStates(happy.stopLedger, ranMs(happy.trace, at(happy, phase), "stopLatencyMs"));
    expect(states("hang")).toEqual([false, false, false, false]);
    expect(states("detect")).toEqual([true, false, false, false]);
    expect(states("stop")).toEqual([true, true, true, false]);
    expect(states("safe")).toEqual([true, true, true, true]);
    const i = at(happy, "safe");
    expect(brightMs(happy.stopLedger, ranMs(happy.trace, i, "stopLatencyMs"))).toBe(happy.trace[i].stopLatencyMs);
    expect(happy.trace[i].stopLatencyMs).toBe(42);
  });
  it("on the scenario: a frame is on the glass from the first step, the stop closes at 40", () => {
    expect(brightMs(silent.frameLedger, ranMs(silent.trace, 0, "glassToGlassMs"))).toBe(46);
    const last = silent.trace.length - 1;
    expect(brightMs(silent.stopLedger, ranMs(silent.trace, last, "stopLatencyMs"))).toBe(40);
    // Part-way through the lapse nothing is bright yet: 10 of 30 ms.
    expect(brightMs(silent.stopLedger, ranMs(silent.trace, at(silent, "silent"), "stopLatencyMs"))).toBe(0);
  });
});

describe("the ruler", () => {
  const mm = (f: Fixture, phase: string) => rulerMm(f.trace[at(f, phase)], f.stopLedger, K);
  it("is the trace's stop latency times K: 0, 60, 64, 84", () => {
    for (const [phase, want] of [["hang", 0], ["detect", 60], ["stop", 64], ["safe", 84]] as const) {
      const r = mm(happy, phase);
      expect(r.mm).toBe(happy.trace[at(happy, phase)].stopLatencyMs * K);
      expect(r.mm).toBe(want);
      expect(r.started).toBe(true);
    }
  });
  it("hatches the wait: 60 of the 84 mm", () => {
    expect(mm(happy, "detect").waitMm).toBe(60);
    const safe = mm(happy, "safe");
    expect([safe.waitMm, safe.totalWaitMm, safe.totalMm, safe.complete]).toEqual([60, 60, 84, true]);
    expect(mm(happy, "stop").complete).toBe(false);
  });
  it("has not started before the hang", () => {
    expect(mm(happy, "display").started).toBe(false);
    expect(rulerMm(null, happy.stopLedger, K).started).toBe(false);
  });
  it("ends at 80 mm on the scenario, 60 of them the lapse", () => {
    const end = rulerMm(silent.trace[silent.trace.length - 1], silent.stopLedger, K);
    expect([end.mm, end.waitMm, end.totalMm, end.complete]).toEqual([80, 60, 80, true]);
    expect(mm(silent, "silent").mm).toBe(20);
    expect(rulerMm(silent.trace[0], silent.stopLedger, K).started).toBe(false);
  });
});

describe("tagPoint", () => {
  it("is the middle of a wire nothing covers", () => {
    expect(tagPoint({ x: 0, y: 5 }, { x: 10, y: 5 }, [])).toEqual({ x: 5, y: 5 });
  });
  it("moves to the longest stretch on show when a part covers the middle", () => {
    const by = new Map(anatomy.regions.map((r) => [r.id, r]));
    const gpu = by.get("gpu")!;
    const dgpu = by.get("dgpu")!;
    const memory = by.get("memory")!;
    const y = 19;
    const p = tagPoint({ x: gpu.x + gpu.w, y }, { x: dgpu.x, y }, [memory]);
    expect(p.x).toBeGreaterThan(memory.x + memory.w);
    expect(p.x).toBeLessThan(dgpu.x);
  });
});

describe("the description", () => {
  it("names every stage with its milliseconds and whether it has run", () => {
    const i = at(happy, "detect");
    const text = describeLedgers(
      happy.frameLedger,
      ranMs(happy.trace, i, "glassToGlassMs"),
      happy.stopLedger,
      ranMs(happy.trace, i, "stopLatencyMs"),
      rulerMm(happy.trace[i], happy.stopLedger, K),
    );
    expect(text).toContain("Model inference, 14 milliseconds, done");
    expect(text).toContain("Heartbeat window runs out, 30 milliseconds, done");
    expect(text).toContain("Drive removes torque, 10 milliseconds, not yet");
    expect(text).toContain("60 of 84 millimetres");
    expect(text).toContain("illustrative approach speed");
  });
});
