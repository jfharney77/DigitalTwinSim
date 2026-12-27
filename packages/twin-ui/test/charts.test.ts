import { test } from "node:test";
import assert from "node:assert/strict";
import {
  fieldLabel,
  linePath,
  nearestStep,
  resolveCharts,
  stackSegments,
  xPositions,
} from "../src/components/charts/chartLogic.ts";
import type { StackChart } from "../src/components/charts/chartLogic.ts";

const TRACE = [
  { load: 0, liquid: 0, air: 0, volts: 800 },
  { load: 100, liquid: 70, air: 30, volts: 800 },
  { load: 250, liquid: 175, air: 75, volts: 800 },
];
const SPECS = [
  { fields: ["load", "volts"], kind: "line" as const, unit: "W" },
  { fields: ["liquid", "air"], kind: "stack" as const, unit: "W", total: "load", title: "Heat by path" },
];

test("a stacked group's segments sum to its declared total on every step", () => {
  const stack = resolveCharts(SPECS, TRACE).find((c): c is StackChart => c.kind === "stack")!;
  const height = 100;
  TRACE.forEach((step, i) => {
    const segments = stackSegments(stack, i, height);
    const values = segments.reduce((sum, s) => sum + s.value, 0);
    assert.equal(values, step.load, `step ${i}: values`);
    assert.equal(values, stack.totals[i]);
    // Drawn: heights sum to the total's height on the shared scale, and stack without gaps.
    const drawn = segments.reduce((sum, s) => sum + s.height, 0);
    assert.ok(Math.abs(drawn - (step.load / stack.max) * height) < 1e-9, `step ${i}: heights`);
    assert.ok(Math.abs(segments[segments.length - 1].y - (height - drawn)) < 1e-9);
  });
});

test("a field with a constant value collapses to text, not a chart", () => {
  const charts = resolveCharts(SPECS, TRACE);
  const volts = charts.find((c) => c.kind === "constant");
  assert.deepEqual(volts, { kind: "constant", field: "volts", label: "volts", unit: "W", value: 800 });
  assert.equal(charts.filter((c) => c.kind === "line").length, 1);
});

test("labels fall back to the field name in words", () => {
  assert.equal(fieldLabel("busbarAmps"), "busbar amps");
  const [line] = resolveCharts([{ fields: ["load"], kind: "line", labels: ["IT load"] }], TRACE);
  assert.equal(line.kind === "line" && line.label, "IT load");
});

test("x positions are even by default and follow the timeline's segments when given", () => {
  assert.deepEqual(xPositions(3), [0, 50, 100]);
  assert.deepEqual(xPositions(3, [10, 80, 10]), [5, 50, 95]);
  assert.deepEqual(xPositions(1), [50]);
  assert.equal(nearestStep([0, 50, 100], 70), 1);
  assert.equal(nearestStep([5, 50, 95], 99), 2);
});

test("a line can be drawn only as far as the cursor", () => {
  const full = linePath([0, 1, 2], [0, 50, 100], 0, 2);
  const part = linePath([0, 1, 2], [0, 50, 100], 0, 2, 1);
  assert.equal(full.split("L").length, 3);
  assert.equal(part.split("L").length, 2);
});
