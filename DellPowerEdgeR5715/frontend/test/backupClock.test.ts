// The backup page's pure helpers. Run with `npm test` (node --test).
// The fixture is saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  NICS_GBE,
  PORTS,
  PROCESSORS,
  READERS,
  STRIPS_KIB,
  armAngle,
  armPose,
  bindingLabel,
  changed,
  duration,
  findBuild,
  litCores,
  stripLabel,
} from "../src/backupClock.ts";
import type { BuildKey, BuildTimes } from "../src/backupClock.ts";

interface Fixture {
  builds: BuildTimes[];
  scenarios: Record<
    string,
    {
      build: BuildKey;
      clock: { ingestMinutes: number; restoreHoursPerTb: number; verifyDays: number; cpuBoundStages: number };
      steps: { phase: string; elapsedHours: number; label: string }[];
    }
  >;
}

const fx: Fixture = JSON.parse(readFileSync(new URL("./fixtures/builds.json", import.meta.url), "utf8"));
const STORY: BuildKey = { processor: "9015", stripKib: 64, nicGbe: 25, ports: 1, verifyReaders: 16 };

test("the controls' option lists span exactly the engine's grid", () => {
  const n = PROCESSORS.length * STRIPS_KIB.length * NICS_GBE.length * PORTS.length * READERS.length;
  assert.equal(n, 288);
  assert.equal(fx.builds.length, n);
  for (const processor of PROCESSORS)
    for (const stripKib of STRIPS_KIB)
      for (const nicGbe of NICS_GBE)
        for (const ports of PORTS)
          for (const verifyReaders of READERS)
            assert.ok(findBuild(fx.builds, { processor, stripKib, nicGbe, ports, verifyReaders }));
});

test("every scenario's build is found and carries the scenario's own clock", () => {
  for (const [id, s] of Object.entries(fx.scenarios)) {
    const row = findBuild(fx.builds, s.build);
    assert.ok(row, id);
    assert.equal(row.ingestMinutes, s.clock.ingestMinutes, id);
    assert.equal(row.restoreHoursPerTb, s.clock.restoreHoursPerTb, id);
    assert.equal(row.verifyDays, s.clock.verifyDays, id);
    assert.equal(row.cpuBoundStages, 0, id);
  }
});

test("the story is 12.1 minutes, 1.63 hours a terabyte and 6.87 days", () => {
  const row = findBuild(fx.builds, STORY)!;
  assert.deepEqual([row.ingestMinutes, row.restoreHoursPerTb, row.verifyDays], [12.1, 1.63, 6.87]);
  assert.deepEqual([row.ingestBinding, row.restoreBinding, row.verifyBinding], ["disks-sequential", "disks-seek", "disks-seek"]);
});

test("a build outside the grid is not found", () => {
  assert.equal(findBuild(fx.builds, { ...STORY, nicGbe: 40 }), null);
  assert.equal(findBuild(fx.builds, { ...STORY, processor: "9845" }), null);
});

test("changing the processor changes none of the three times, on every build", () => {
  for (const row of fx.builds) {
    for (const processor of PROCESSORS) {
      const other = findBuild(fx.builds, { ...row, processor })!;
      assert.deepEqual(changed(row, other), []);
    }
  }
});

test("the link, the strip and the readers each move the clocks they should", () => {
  const story = findBuild(fx.builds, STORY)!;
  assert.deepEqual(changed(story, findBuild(fx.builds, { ...STORY, nicGbe: 10 })!), ["ingest"]);
  assert.deepEqual(changed(story, findBuild(fx.builds, { ...STORY, nicGbe: 1 })!), ["ingest", "restore"]);
  assert.deepEqual(changed(story, findBuild(fx.builds, { ...STORY, stripKib: 1024 })!), ["restore", "verify"]);
  assert.deepEqual(changed(story, findBuild(fx.builds, { ...STORY, verifyReaders: 1 })!), ["verify"]);
  assert.deepEqual(changed(story, findBuild(fx.builds, { ...STORY, ports: 2 })!), []);
});

test("durations read the way the engine's labels do", () => {
  assert.equal(duration(0.2016), "12.1 minutes");
  assert.equal(duration(1.63), "1.63 hours");
  assert.equal(duration(164.94), "6.87 days");
  assert.equal(duration(47.9), "47.90 hours");
  const story = fx.scenarios["backup-night"].steps;
  assert.ok(story[3].label.endsWith(duration(story[3].elapsedHours)));
});

test("strip sizes and bindings have plain names", () => {
  assert.equal(stripLabel(64), "64 KiB");
  assert.equal(stripLabel(1024), "1 MiB");
  assert.equal(bindingLabel("disks-seek"), "disks, seeking");
  assert.equal(bindingLabel("network"), "network link");
});

test("arms are together when writing in order and scattered when seeking", () => {
  assert.equal(armPose("idle"), "parked");
  assert.equal(armPose("ingest"), "steady");
  assert.equal(armPose("restore"), "scattered");
  assert.equal(armPose("verify"), "scattered");
  assert.equal(armPose("done"), "parked");
  const steady = Array.from({ length: 12 }, (_, d) => armAngle("steady", d, 2));
  assert.equal(new Set(steady).size, 1);
  const scattered = Array.from({ length: 12 }, (_, d) => armAngle("scattered", d, 7));
  assert.ok(new Set(scattered).size >= 6);
  for (const a of scattered) assert.ok(a >= 6 && a <= 42);
  assert.deepEqual(scattered, Array.from({ length: 12 }, (_, d) => armAngle("scattered", d, 7)));
  assert.equal(armAngle("parked", 3, 5), 0);
});

test("any work lights at least one core and never more than the processor has", () => {
  assert.equal(litCores(0, 8), 0);
  assert.equal(litCores(0.6, 8), 1);
  assert.equal(litCores(6.91, 8), 7);
  assert.equal(litCores(6.91, 32), 7);
  assert.equal(litCores(40, 8), 8);
});
