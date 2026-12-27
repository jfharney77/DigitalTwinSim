import { test } from "node:test";
import assert from "node:assert/strict";
import { componentLine } from "../src/healthLine.ts";

test("names the component that set the worst score", () => {
  assert.equal(
    componentLine({ capacity: 100, performance: 60, config: 100 }),
    "capacity 100 · performance 60 · config 100. Worst: performance.",
  );
});

test("names both on a tie, none when all are full", () => {
  assert.match(componentLine({ capacity: 70, performance: 70, config: 100 }), /Worst: capacity and performance\.$/);
  assert.match(componentLine({ capacity: 100, performance: 100, config: 100 }), /Nothing below 100\.$/);
});
