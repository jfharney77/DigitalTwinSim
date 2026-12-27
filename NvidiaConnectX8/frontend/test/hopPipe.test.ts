// DCI-359: the pipe drawing's layout. The fixture is the backend's own
// answer, kept equal to it by backend/tests/test_pcie.py.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { describe, pipe } from "../src/hopPipe.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/path.json", import.meta.url), "utf8"),
);

test("five hops fill the width in order, the port twice as long", () => {
  const p = pipe(fx.default.hops, 96, 6);
  assert.deepEqual(p.segments.map((s) => s.id), ["gpu-a", "adapter-a", "port", "adapter-b", "gpu-b"]);
  assert.deepEqual(p.segments.map((s) => s.w), [16, 16, 32, 16, 16]);
  p.segments.forEach((s, i) => i && assert.equal(s.x, p.segments[i - 1].x + p.segments[i - 1].w));
  const last = p.segments[4];
  assert.equal(last.x + last.w, 96);
});

test("thickness follows Gb/s: the binding PCIe hop is thinner than the wire", () => {
  const p = pipe(fx.default.hops, 96, 6);
  const by = Object.fromEntries(p.segments.map((s) => [s.id, s]));
  assert.equal(p.pathGbps, 504.1);
  assert.equal(p.fullGbps, 944);
  assert.ok(by["gpu-a"].limiting && by["gpu-b"].limiting);
  assert.ok(by["gpu-a"].thickness < by["port"].thickness);
  assert.ok(by["port"].thickness < by["adapter-a"].thickness); // Gen6 clears the port
  assert.equal(by["adapter-a"].thickness, 6);
  assert.ok(Math.abs(by["port"].thickness - (800 / 944) * 6) < 1e-9);
  // The flow is as thick as the slowest hop everywhere, and fills that hop.
  for (const s of p.segments) {
    assert.equal(s.flow, by["gpu-a"].thickness);
    assert.ok(s.flow <= s.thickness);
    assert.equal(s.limiting, s.flow === s.thickness);
  }
});

test("Gen6 everywhere: only the port binds", () => {
  const p = pipe(fx.allGen6.hops, 96, 6);
  assert.deepEqual(p.segments.filter((s) => s.limiting).map((s) => s.id), ["port"]);
  assert.equal(p.pathGbps, 800);
});

test("a Gen4 hop is a quarter as thick as Gen6, and never thinner than the floor", () => {
  const p = pipe(fx.gen4.hops, 96, 6);
  const slow = p.segments.find((s) => s.limiting)!;
  assert.equal(slow.id, "adapter-a");
  assert.ok(Math.abs(slow.thickness - (252.1 / 944) * 6) < 1e-9);
  assert.equal(pipe(fx.gen4.hops, 96, 6, 3).segments[1].thickness, 3);
  assert.deepEqual(pipe([], 96, 6).segments, []);
});

test("the description names every hop, the slowest, and the share", () => {
  const text = describe(fx.default.hops, fx.default.lineRateUsedPercent);
  assert.match(text, /Server A: GPU link, Gen5 x16, 504\.1 Gb\/s, the slowest/);
  assert.match(text, /Network port and cable, 800 Gb\/s;/);
  assert.match(text, /504\.1 Gb\/s gets through, 63% of the port's rate\./);
  assert.equal(describe([], 0), "");
});
