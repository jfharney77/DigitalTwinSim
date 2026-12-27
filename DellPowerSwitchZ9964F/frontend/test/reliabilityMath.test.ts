// TI-063: the sliders' arithmetic matches the backend. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { hoursText, rates, shareText } from "../src/reliabilityMath.ts";
import type { ReliabilityDesign } from "../src/types.ts";

const design = (
  switches: number, linkEnds: number, leaves: number, endpointsPerLeaf: number,
) => ({ switches, linkEnds, leaves, endpointsPerLeaf, accessLinkEnds: 262_144 }) as ReliabilityDesign;
const TWO = design(768, 524_288, 512, 256);
const THREE = design(2_560, 786_432, 1_024, 128);

test("the default estimates give the backend's figures", () => {
  // backend/tests/test_reliability.py pins these.
  const a = rates(TWO, 200_000, 5_000_000, 4);
  const b = rates(THREE, 200_000, 5_000_000, 4);
  assert.equal(hoursText(a.hoursPerSwitchFailure), "260");
  assert.equal(hoursText(b.hoursPerSwitchFailure), "78.1");
  assert.equal(hoursText(a.hoursPerLinkEndFailure), "9.5");
  assert.equal(hoursText(b.hoursPerLinkEndFailure), "6.4");
  assert.equal(a.interruptsPerWeek.toFixed(1), "18.3");
  assert.equal(b.interruptsPerWeek.toFixed(1), "28.6");
  assert.equal(a.cuttingInterruptsPerWeek.toFixed(1), "9.2");
  assert.equal(b.cuttingInterruptsPerWeek.toFixed(1), "9.7");
  assert.equal(Math.round(a.strandedEndpointHoursPerYear), 22_964);
  assert.equal(a.strandedEndpointHoursPerYear, b.strandedEndpointHoursPerYear);
});

test("which part drives the count follows the sliders", () => {
  assert.match(shareText(rates(TWO, 200_000, 5_000_000, 4).linkShare), /^Link ends are 96%/);
  assert.match(shareText(rates(TWO, 50_000, 50_000_000, 4).linkShare), /^Switches are 59%/);
});
