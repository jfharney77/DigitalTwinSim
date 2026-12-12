// DCI-101: the supply bar, the engine labels and the boost window, checked
// without a DOM. Run with `npm test` (node --test, the twin-ui setup). The
// traces are saved from the engine's guided scenarios and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BATTERY_HELPING,
  MIN_SEGMENT,
  batteryHelping,
  boostCaption,
  boostDraining,
  boostFraction,
  cpuStep,
  engineLabel,
  powerGlyphs,
  ratingAt,
  sideTotal,
  stepLabel,
  supplyDomain,
  supplyLayout,
  supplyRows,
  supplySides,
} from "../src/powerGlyphs.ts";
import type { DeviceConfig, PlState, SimEvent, SimState } from "../src/types.ts";

type Entry = {
  guided: boolean;
  config: DeviceConfig;
  events: SimEvent[];
  columns: Record<string, number[]>;
};
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/supply-traces.json", import.meta.url), "utf8"),
) as { boostWindowS: number; plStates: PlState[]; scenarios: Record<string, Entry> };

// The bar is as long as the map is wide.
const BAR_UNITS = 100;
// The map as the page draws it: a 105-unit viewBox measured at 706 px wide in
// a 1,440 px window (Playwright, 2026-12-09). The drawn rows are equal by
// construction; the second check below is the tick's own fields, whose 0.1 W
// rounding is what the half pixel has to absorb.
const PX_PER_UNIT = 706 / 105;

function traceOf(id: string): SimState[] {
  const e = FX.scenarios[id];
  const n = e.columns.cpuPowerW.length;
  return Array.from({ length: n }, (_, t) => {
    const row: Record<string, unknown> = { t };
    for (const [k, col] of Object.entries(e.columns)) row[k] = col[t];
    row.plState = FX.plStates[e.columns.plState[t]];
    row.poweredOn = e.columns.poweredOn[t] === 1;
    return row as unknown as SimState;
  });
}
const desktopOf = (id: string) => FX.scenarios[id].config.formFactor === "desktop";
const guidedIds = Object.keys(FX.scenarios).filter((id) => FX.scenarios[id].guided);
const allIds = Object.keys(FX.scenarios);
const near = (a: number, b: number, tol: number, msg?: string) =>
  assert.ok(Math.abs(a - b) <= tol, `${msg ?? ""} ${a} vs ${b} (tol ${tol})`);

test("the fixture holds every guided scenario it draws and the three extra devices", () => {
  assert.equal(guidedIds.length, 9); // 9th: pm14-burst (DCI-157)
  assert.ok(allIds.includes("tower-aaa") && allIds.includes("promax-no-npu") && allIds.includes("aio-burst"));
});

test("on every tick of every scenario the two sides of the bar are the same length, to half a pixel", () => {
  let ticks = 0;
  let worstPx = 0;
  let worstW = 0;
  let off = 0;
  for (const id of allIds) {
    const trace = traceOf(id);
    const e = FX.scenarios[id];
    const desktop = desktopOf(id);
    const domain = supplyDomain(trace, desktop, [ratingAt(e.config, e.events, 1e9), ratingAt(e.config, e.events, -1)]);
    for (const s of trace) {
      ticks++;
      // As drawn: segments from the ledger layout.
      const lay = supplyLayout(s, desktop, domain, BAR_UNITS);
      near(lay.leftWidth * PX_PER_UNIT, lay.rightWidth * PX_PER_UNIT, 0.5, `${id} t=${s.t} drawn`);
      // And from the tick's own fields, each side summed independently.
      const { sources, sinks } = supplySides(s, desktop);
      const px = (BAR_UNITS / domain) * PX_PER_UNIT;
      const gap = Math.abs(sideTotal(sources) - sideTotal(sinks)) * px;
      worstPx = Math.max(worstPx, gap);
      worstW = Math.max(worstW, Math.abs(sideTotal(sources) - sideTotal(sinks)));
      assert.ok(gap <= 0.5, `${id} t=${s.t}: sides differ by ${gap.toFixed(3)} px`);
      // The bar never runs off the map.
      assert.ok(lay.leftWidth <= BAR_UNITS + 4 * MIN_SEGMENT, `${id} t=${s.t} overflows`);
      if (!s.poweredOn) {
        off++;
        assert.equal(lay.bands.length, 0, `${id} t=${s.t}: off draws nothing`);
        continue;
      }
      // The two sides sum to system power plus charge power.
      near(sideTotal(sinks), s.systemPowerW + s.chargeW, 0.31, `${id} t=${s.t} sinks`);
      near(sideTotal(sources), s.systemPowerW + s.chargeW, 0.31, `${id} t=${s.t} sources`);
    }
  }
  assert.ok(ticks > 12000);
  console.log(`  ${ticks} ticks; worst difference between the sides ${worstPx.toFixed(3)} px, ${worstW.toFixed(3)} W; ${off} ticks powered off`);
});

test("the spec's four frames: rows sum to system + charge on both sides", () => {
  const frames: [string, number, number, number][] = [
    // scenario, t, charger DC, battery
    ["undersized-charger", 300, 180.0, 75.7],
    ["undersized-charger", 600, 180.0, 46.7],
    ["three-engines", 27, 0, 122.0],
    ["three-engines", 28, 0, 89.0],
  ];
  for (const [id, t, charger, battery] of frames) {
    const s = traceOf(id)[t];
    const rows = supplyRows(s, false);
    const from = (n: string) => rows.filter((r) => r.from === n).reduce((a, r) => a + r.value, 0);
    near(from("charger"), charger, 0.05, `${id} ${t} charger`);
    near(from("battery"), battery, 0.11, `${id} ${t} battery`);
    const total = rows.reduce((a, r) => a + r.value, 0);
    near(total, s.systemPowerW + s.chargeW, 0.11, `${id} ${t} total`);
    for (const sink of ["cpu", "gpu", "npu", "base", "fans"] as const) {
      const key = ({ cpu: "cpuPowerW", gpu: "gpuPowerW", npu: "npuPowerW", base: "basePowerW", fans: "fanPowerW" } as const)[sink];
      const to = rows.filter((r) => r.to === sink).reduce((a, r) => a + r.value, 0);
      near(to, s[key], 0.11, `${id} ${t} ${sink}`);
    }
  }
});

test("undersized charger at 300 s: the battery segment is about 42% of the charger's, and it pays for GPU watts", () => {
  const id = "undersized-charger";
  const trace = traceOf(id);
  const e = FX.scenarios[id];
  const g = powerGlyphs(e.config, e.events, trace, 300, FX.boostWindowS, 3);
  assert.equal(g.ratingW, 180);
  const lay = supplyLayout(trace[300], false, g.domainW, BAR_UNITS);
  const charger = lay.sources.find((n) => n.name === "charger")!;
  const battery = lay.sources.find((n) => n.name === "battery")!;
  near(battery.height / charger.height, 75.7 / 180, 0.005);
  // The charger's segment ends exactly at its rating's tick; the battery starts there.
  near(charger.height, (180 / g.domainW) * BAR_UNITS, 1e-6);
  near(battery.y, charger.height, 1e-9);
  assert.equal(batteryHelping(trace[300]), true);
  assert.equal(BATTERY_HELPING, "battery helping the charger");
  const fromBattery = supplyRows(trace[300]).filter((r) => r.from === "battery");
  assert.deepEqual(fromBattery.map((r) => r.to), ["gpu"]);
  near(fromBattery[0].value, 75.7, 0.11);
});

test("the battery is flagged only when plugged in and discharging", () => {
  const u = traceOf("undersized-charger");
  assert.equal(batteryHelping(u[60]), false, "idle on the 330 W charger: charging or full");
  assert.equal(batteryHelping(u[300]), true);
  const onBattery = traceOf("three-engines");
  assert.ok(onBattery[27].batteryDischargeW > 0);
  assert.equal(batteryHelping(onBattery[27]), false, "unplugged: the battery is the only source, not a helper");
  for (const id of allIds) {
    for (const s of traceOf(id)) {
      assert.equal(batteryHelping(s), s.acInputW > 0 && s.batteryDischargeW > 0);
    }
  }
});

test("the rating follows a charger swap", () => {
  const e = FX.scenarios["undersized-charger"];
  assert.equal(ratingAt(e.config, e.events, 0), e.config.chargerW);
  assert.equal(ratingAt(e.config, e.events, 119), e.config.chargerW);
  assert.equal(ratingAt(e.config, e.events, 120), 180);
});

test("three engines: the boost bar is full at 0 s, empty at 28 s, and the CPU label reads 88 → 55 W", () => {
  const trace = traceOf("three-engines");
  const w = FX.boostWindowS;
  assert.equal(w, 28);
  assert.equal(boostFraction(trace[0], w), 1);
  near(boostFraction(trace[14], w), 0.5, 1e-9);
  assert.ok(boostFraction(trace[27], w) > 0);
  assert.equal(boostFraction(trace[28], w), 0);
  for (let t = 1; t <= 28; t++) {
    assert.ok(boostFraction(trace[t], w) < boostFraction(trace[t - 1], w), `drains at ${t}`);
  }
  assert.equal(cpuStep(trace, 27), null);
  for (const t of [28, 29, 30]) {
    assert.equal(stepLabel(cpuStep(trace, t)!), "88 → 55 W", `t=${t}`);
  }
  assert.equal(cpuStep(trace, 31), null);
  assert.equal(engineLabel(trace[27].cpuPowerW), "88 W");
  assert.equal(engineLabel(trace[31].cpuPowerW), "55 W");
  // A load step re-arms the window; that is not an emptying.
  assert.equal(boostFraction(trace[400], w), 1);
  assert.equal(cpuStep(trace, 400), null);
});

test("the caption counts down at level 3 and up, and stays plain below", () => {
  const trace = traceOf("three-engines");
  assert.equal(boostDraining(trace, 22), true);
  assert.equal(boostCaption(3, trace[22].boostLeftS, true), "PL2 → PL1 in 6 s");
  assert.equal(boostCaption(5, trace[22].boostLeftS, true), "PL2 → PL1 in 6 s");
  assert.equal(boostCaption(1, trace[22].boostLeftS, true), "PL2 window");
  assert.equal(boostCaption(2, trace[22].boostLeftS, true), "PL2 window");
  assert.equal(boostDraining(trace, 28), false);
  // Idle with the window armed: nothing is being spent.
  const idle = traceOf("undersized-charger");
  assert.equal(idle[10].boostLeftS, 28);
  assert.equal(boostDraining(idle, 10), false);
  assert.equal(boostCaption(3, 28, false), "PL2 window ready");
});

test("an engine the device does not have reads as a dash", () => {
  assert.equal(engineLabel(null), "—");
  assert.equal(engineLabel(undefined), "—");
  assert.equal(engineLabel(0), "0 W");
  assert.equal(engineLabel(163.6), "164 W");
  const e = FX.scenarios["promax-no-npu"];
  const g = powerGlyphs(e.config, e.events, traceOf("promax-no-npu"), 30, FX.boostWindowS, 3);
  assert.equal(g.hasNpu, false);
  assert.equal(engineLabel(g.hasNpu ? traceOf("promax-no-npu")[30].npuPowerW : null), "—");
});

test("the tower draws one source, the PSU, and no battery", () => {
  const id = "tower-aaa";
  const trace = traceOf(id);
  const e = FX.scenarios[id];
  const g = powerGlyphs(e.config, e.events, trace, 60, FX.boostWindowS, 3);
  assert.equal(g.desktop, true);
  assert.equal(g.ratingW, e.config.psuCapacityW);
  for (const s of trace) {
    const lay = supplyLayout(s, true, g.domainW, BAR_UNITS);
    assert.deepEqual(lay.sources.map((n) => n.name), ["psu"]);
    assert.equal(batteryHelping(s), false);
    assert.ok(!lay.sinks.some((n) => n.name === "charge"));
  }
});

test("a segment too small to see is drawn at the minimum and says so", () => {
  const s = traceOf("three-engines")[27]; // fans at 0.1 W
  const e = FX.scenarios["three-engines"];
  const g = powerGlyphs(e.config, e.events, traceOf("three-engines"), 27, FX.boostWindowS, 3);
  const lay = supplyLayout(s, false, g.domainW, BAR_UNITS);
  const fans = lay.sinks.find((n) => n.name === "fans")!;
  assert.equal(fans.enlarged, true);
  near(fans.height, MIN_SEGMENT, 1e-9);
});

test("the all-in-one draws one PSU source and its panel among the loads", () => {
  const trace = traceOf("aio-burst");
  const e = FX.scenarios["aio-burst"];
  const g = powerGlyphs(e.config, e.events, trace, 10, FX.boostWindowS, 3);
  assert.equal(g.desktop, true);
  assert.equal(g.ratingW, 160);
  assert.equal(g.hasGpu, false);
  const lay = supplyLayout(trace[10], true, g.domainW, BAR_UNITS);
  assert.deepEqual(lay.sources.map((n) => n.name), ["psu"]);
  const panel = lay.sinks.find((n) => n.name === "panel")!;
  assert.ok(panel.value === 15);
});
