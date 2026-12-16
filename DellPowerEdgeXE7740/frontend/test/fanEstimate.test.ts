// DCI-244: the rows tests/test_airflow.py pins, from the browser's copy.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fanEstimate, nameplateHeadroom } from "../src/fanEstimate.ts";

const M = {
  fullFanWatts: 2160, otherWatts: 1200, calWatts: 4800, calInletC: 30,
  airLimitC: 70, minAirflow: 0.3, guaranteedWatts: 5800,
};

for (const [cards, inlet, fan, load, headroom] of [
  [4800, 30, 2160, 8160, -2360],
  [4800, 25, 1517, 7517, -1717],
  [4800, 20, 1106, 7106, -1306],
  [1200, 35, 58, 2458, 3342],
  [3640, 30, 942, 5782, 18],
]) {
  test(`${cards} W of cards at ${inlet} C`, () => {
    const e = fanEstimate(M, cards, inlet);
    assert.deepEqual([e.fanW, e.loadW, e.headroomW], [fan, load, headroom]);
  });
}

test("eight 600 W cards at 35 C are past the fans", () => {
  const e = fanEstimate(M, 4800, 35);
  assert.equal(e.airflow.toFixed(2), "1.14");
  assert.equal(e.fanW, null);
});

test("nameplate headroom is the walk's", () => {
  assert.equal(nameplateHeadroom(M, 4800), -2360);
  assert.equal(nameplateHeadroom(M, 1200), 1240);
});
