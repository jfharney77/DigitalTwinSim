import assert from "node:assert/strict";
import { test } from "node:test";
import { humidityLine, leansOn, percent, ratioLine, withSiteAir, years } from "../src/siteAir.ts";
import type { Environment, MetalLife, SiteAir } from "../src/types.ts";

const env: Environment = { inletC: 25, altitudeM: 0, dust: "moderate", filterMonths: 0, vibration: "none" };

test("turning the model off removes every site-air key from the request", () => {
  const on = withSiteAir(env, true);
  assert.equal(on.rhPct, 60);
  assert.equal(on.silverRateAMonth, 150);
  assert.deepEqual(withSiteAir({ ...on, rhPct: 80 }, false), env);
  // Turning it on keeps what the reader had already set.
  assert.equal(withSiteAir({ ...env, rhPct: 80 }, true).rhPct, 80);
});

test("years and percents read plainly at both ends", () => {
  assert.equal(years(null), "no limit");
  assert.equal(years(1734.4), "over 200 y");
  assert.equal(years(59.24), "59 y");
  assert.equal(years(3.07), "3.1 y");
  assert.equal(percent(0), "0%");
  assert.equal(percent(0.01), "under 0.1%");
  assert.equal(percent(7.28), "7.3%");
});

const metal = (offOverOn: number | null): MetalLife => ({
  metal: "copper", couponRateAMonth: 800, severity: "G2", onRatio: 0.0128,
  boardRateAMonth: 10.2, offOverOn, medianYears: 1734.4, lossFiveYearsPct: 0, yearsToOnePct: 269.7,
});

test("the ratio is said the way round that is larger", () => {
  assert.equal(ratioLine(metal(78.1)), "78 times faster switched off than running");
  assert.equal(ratioLine(metal(3.4)), "3.4 times faster switched off than running");
  assert.equal(ratioLine(metal(0.5)), "2.0 times faster running than switched off");
  assert.equal(ratioLine(metal(1)), "the same running or switched off");
  assert.equal(ratioLine(metal(null)), "no rate while running");
});

const air: SiteAir = {
  isaClass: "G2", inletRhPct: 80, boardRhPct: 34.5, dewPointC: 26.2, condensingSeconds: 0,
  wetDustOff: true, wetDustOn: false, poweredFraction: 1, chemFilterEff: 0, metals: [],
  bindingMetal: "silver", lossFiveYearsPct: 0,
  lifeSensitivity: { n: 0.84, beta: 0.91, h_d: 0.02, w: -0.03, ea_ev: -0.56 },
  lossSigmaSensitivity: 10.4, note: "",
};

test("the humidity line puts each state on its side of the 60% line", () => {
  assert.equal(humidityLine(air), "running 35% (below the 60% line) · off 80% (at or above)");
});

test("the card names the guess the life leans on most", () => {
  assert.equal(leansOn(air), "wet-dust step height: 1% more moves the life +0.9%");
  assert.equal(leansOn({ ...air, lifeSensitivity: { n: 0, beta: 0, h_d: 0, w: 0, ea_ev: 0 } }), null);
  assert.match(leansOn({ ...air, lifeSensitivity: { n: 0.1, ea_ev: -0.6 } }) ?? "", /activation energy.*−0\.6%/);
});
