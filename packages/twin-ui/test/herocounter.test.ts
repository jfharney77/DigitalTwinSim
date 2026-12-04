import { test } from "node:test";
import assert from "node:assert/strict";
import {
  heroAccessibleName,
  heroCountersFromTrace,
  isExpected,
  sparkGeometry,
} from "../src/components/herocounter/heroLogic.ts";

const TRACE = [
  { disturbed: 0, cfDisturbed: 0 },
  { disturbed: 0, cfDisturbed: 2 },
  { disturbed: 0, cfDisturbed: 3 },
];
const SPEC = {
  field: "disturbed",
  label: "neighbours disturbed",
  expected: 0,
  meaning: "a tenant lost work to a fault it did not cause",
  counterfactualField: "cfDisturbed",
  counterfactualLabel: "time-slicing",
};

test("value, counterfactual and history are read from the trace", () => {
  const [c] = heroCountersFromTrace([SPEC], TRACE, 2);
  assert.equal(c.value, 0);
  assert.deepEqual(c.history, [0, 0, 0]);
  assert.deepEqual(c.counterfactual, { label: "time-slicing", value: 3, history: [0, 2, 3] });
  assert.equal(c.cursor, 2);
  assert.deepEqual(heroCountersFromTrace([SPEC], [], 0), []);
  assert.deepEqual(heroCountersFromTrace(undefined, TRACE, 0), []);
});

test("a counterfactual may be one value for the whole trace", () => {
  const [c] = heroCountersFromTrace(
    [{ ...SPEC, counterfactualField: null, counterfactualValue: 5 }], TRACE, 0);
  assert.deepEqual(c.counterfactual, { label: "time-slicing", value: 5 });
});

test("the accessible name carries the value and what it means", () => {
  const [ok] = heroCountersFromTrace([SPEC], TRACE, 2);
  const name = heroAccessibleName(ok);
  assert.match(name, /neighbours disturbed: 0, as expected/);
  assert.match(name, /would mean a tenant lost work/);
  assert.match(name, /time-slicing: 3/);

  const off = heroAccessibleName({ ...ok, value: 2 });
  assert.match(off, /neighbours disturbed: 2, expected 0/);
  assert.match(off, /This means a tenant lost work/);
  assert.equal(isExpected(2, 0), false);
  assert.equal(isExpected(0, 0), true);
});

test("the sparkline's scale always holds the expected value", () => {
  const geo = sparkGeometry([[5, 6, 7]], 0, 120, 26);
  assert.ok(geo.baselineY > geo.y(5));
  assert.ok(geo.baselineY <= 26);
  const flat = sparkGeometry([[0, 0, 0]], 0, 120, 26);
  assert.ok(Number.isFinite(flat.y(0)));
});
