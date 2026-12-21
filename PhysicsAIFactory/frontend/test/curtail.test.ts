// DCI-295: the curtailment table's wording and event edits, checked without
// a DOM against reports saved from the engine (backend/tests/test_curtail.py
// keeps the fixture current).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  againstCheapest,
  closedForm,
  how,
  metLine,
  withFraction,
  withMethod,
  withNotice,
} from "../src/curtail.ts";
import type { CurtailReport, SimEvent } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/curtail.json", import.meta.url), "utf8"),
) as Record<string, CurtailReport>;
const calls = FX["the-utility-calls"];
const deep = FX["the-utility-calls-deep"];
const missed = FX["missed"];

test("each row says how it met the request", () => {
  const [clock, shrink, stop] = calls.rows;
  assert.equal(how(clock), "clock 0.895 of full");
  assert.equal(how(shrink), "140 GPUs idle (24.3%), 2 restarts");
  assert.equal(how(stop), "576 GPUs idle (100.0%), 1 restart");
  assert.equal(how(deep.rows[0]), "clock at its floor, 0.50, and work held back");
});

test("the dearer rows are priced against the cheapest", () => {
  assert.equal(calls.cheapest, "clock");
  assert.equal(againstCheapest(calls, calls.rows[0]), "");
  assert.equal(againstCheapest(calls, calls.rows[1]), "6.1 × clock");
  assert.equal(againstCheapest(calls, calls.rows[2]), "14.8 × clock");
});

test("the summary line says whether the grid request was met", () => {
  assert.equal(
    metLine(calls),
    "Grid request met: yes (20% for 2 h, held at 0.683 MW of 0.683 MW)",
  );
  assert.match(metLine(missed), /^Grid request met: no \(90% for 2 h: 0\.149 MW drawn, 0\.085 MW allowed\)/);
});

test("the closed form is per GPU and names the clock's floor", () => {
  assert.equal(
    closedForm(calls),
    "Per GPU at full load, cutting power by 20% needs clock 0.902 and costs 7.1% of the tokens, " +
      "or 22.7% of the GPUs idle. The clock alone carries a cut of up to 72.4% of GPU power, " +
      "at 41.2% fewer tokens.",
  );
  assert.match(closedForm(deep), /cutting power by 80% is past what the clock can do/);
});

test("the event edits touch only the curtail event", () => {
  const events: SimEvent[] = [
    { atH: 250, action: "warm-day", value: 0.2 },
    { atH: 300, action: "curtail", value: 0.2, noticeMin: 30 },
    { atH: 302, action: "end-curtail" },
  ];
  assert.deepEqual(withMethod(events, "shrink")[1], { ...events[1], method: "shrink" });
  assert.deepEqual(withNotice(events, 0)[1], { ...events[1], noticeMin: 0 });
  assert.deepEqual(withFraction(events, 0.8)[1], { ...events[1], value: 0.8 });
  for (const edited of [withMethod(events, "stop"), withNotice(events, 0), withFraction(events, 0.4)]) {
    assert.deepEqual(edited[0], events[0]);
    assert.deepEqual(edited[2], events[2]);
  }
});
