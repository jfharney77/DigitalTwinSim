// DCI-075: the trace as CSV. The header units are compared with what Python's
// twinkit.units.unit_for_name gives each field under the app's real SPEC
// (fixtures/physics-runs.json, written by tools/export_unit_suffixes.py
// --fixture), so the browser's port of the lookup is checked against the
// table the engines are checked against, not against itself.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { csvColumns, csvField, csvFileName, snakeCase, traceToCsv, unitFor } from "../src/csv.ts";
import { UNIT_TABLE } from "../src/unitSuffixes.ts";

type Col = { key: string; snake: string; kind: "scalar" | "object" | "array"; unit: string | null };
const RUNS = JSON.parse(
  readFileSync(new URL("./fixtures/physics-runs.json", import.meta.url), "utf8"),
) as Record<string, { body: unknown; ticks: number; columns: Col[] }>;

/** A minimal RFC 4180 reader, written apart from the writer under test. */
function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (ch === '"') quoted = false;
      else field += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(field); field = ""; }
    else if (ch === "\r" && text[i + 1] === "\n") { row.push(field); rows.push(row); row = []; field = ""; i++; }
    else field += ch;
  }
  if (field !== "" || row.length > 0) { row.push(field); rows.push(row); }
  return rows;
}

// Python's `(a)/(b)` spelled the way a header spells it.
function plain(unit: string | null): string | null {
  if (unit === null) return null;
  const m = unit.match(/^\((.*)\)\/\((.*)\)$/);
  const text = m ? (m[2] === "1" ? m[1] : `${m[1]}/${m[2]}`) : unit;
  return text === "1" ? null : text;
}

test("the headers the spec names carry their units", () => {
  const csv = traceToCsv([{ fanPowerW: 12.5, cpuTempC: 61, foulingPct: 3, alivePsus: 2 }]);
  assert.deepEqual(parseCsv(csv)[0], ["fan_power_w [W]", "cpu_temp_c [°C]", "fouling_pct [%]", "alive_psus"]);
});

test("a field with no known suffix gets no unit", () => {
  assert.equal(unitFor("alivePsus"), null);
  assert.equal(unitFor("phase"), null);
  assert.equal(unitFor("t"), null);
});

test("the longest suffix wins, and a_per_b divides", () => {
  assert.equal(unitFor("deliveredKwh"), "kWh");
  assert.equal(unitFor("itLoadKw"), "kW");
  assert.equal(unitFor("airflowCfm"), "CFM");
  assert.equal(unitFor("tokensPerJoule"), "1/J");
  assert.equal(unitFor("uaKwPerK"), "kW/K");
  assert.equal(unitFor("ioPerChunk"), null);
});

test("snakeCase gives back every physics field's engine name", () => {
  let n = 0;
  for (const [twin, run] of Object.entries(RUNS)) {
    for (const c of run.columns) { assert.equal(snakeCase(c.key), c.snake, `${twin}.${c.key}`); n++; }
  }
  assert.ok(n > 400);
});

test("every physics trace field gets the unit the engine's check gives it", () => {
  assert.deepEqual(Object.keys(RUNS).sort(), Object.keys(UNIT_TABLE.twins).sort());
  assert.equal(Object.keys(RUNS).length, 17);
  let withUnit = 0;
  for (const [twin, run] of Object.entries(RUNS)) {
    for (const c of run.columns) {
      assert.equal(unitFor(c.key, twin), plain(c.unit), `${twin}.${c.key}`);
      if (c.unit !== null) withUnit++;
    }
  }
  assert.ok(withUnit > 300);
});

test("every unit in a physics header is in the exported table", () => {
  for (const [twin, run] of Object.entries(RUNS)) {
    const own = UNIT_TABLE.twins[twin];
    const known = new Set([
      ...Object.values(UNIT_TABLE.suffixes), ...Object.values(own.suffixes), ...Object.values(own.fieldUnits),
    ]);
    const state: Record<string, unknown> = {};
    for (const c of run.columns) state[c.key] = c.kind === "scalar" ? 1 : c.kind === "object" ? { a: 1 } : [1];
    for (const col of csvColumns([state], { twin }).columns) {
      const m = col.header.match(/ \[(.+)\]$/);
      if (!m) continue;
      const ok = known.has(m[1]) || m[1].split("/").every((part) => known.has(part) || part === "1");
      assert.ok(ok, `${twin} ${col.header}`);
    }
  }
});

test("an app's own declarations override the shared suffixes", () => {
  // PhysicsStorage: `_k` is thousands of IOPS, never kelvin.
  assert.equal(unitFor("iopsCapacityK", "PhysicsStorage"), "kIOPS");
  assert.equal(unitFor("iopsCapacityK"), "K");
  // Declared a pure number; named `_c` but a temperature rise.
  assert.equal(unitFor("psuEfficiency", "PhysicsXR"), null);
  assert.equal(unitFor("deltaTC", "PhysicsXR"), "K");
  assert.equal(unitFor("t", "PhysicsXR"), "s");
  assert.equal(unitFor("t", "PhysicsME5"), "min");
});

test("fields are escaped as RFC 4180 asks", () => {
  assert.equal(csvField("plain"), "plain");
  assert.equal(csvField('say "hi", twice'), '"say ""hi"", twice"');
  assert.equal(csvField("two\nlines"), '"two\nlines"');
  const csv = traceToCsv([{ phase: 'ramp, then "hold"', ok: true }, { phase: "line\r\nbreak", ok: false }]);
  assert.deepEqual(parseCsv(csv), [["phase", "ok"], ['ramp, then "hold"', "true"], ["line\r\nbreak", "false"]]);
});

test("a nested object is flattened one level and takes its parent's unit", () => {
  const trace = [
    { t: 0, regionTemps: { "cpu-0": 41.5, inlet: 22 }, sledPowerW: [1, 2], deep: { a: { b: 1 } } },
    { t: 1, regionTemps: { "cpu-0": 43.25, inlet: 22 }, sledPowerW: [3, 4], deep: { a: { b: 2 } } },
  ];
  const lines = traceToCsv(trace, { twin: "PhysicsXR" }).split("\r\n");
  assert.equal(lines[0], "# not exported (lists and nested values): sled_power_w deep");
  assert.equal(lines[1], "t [s],region_temps.cpu-0 [°C],region_temps.inlet [°C]");
  assert.equal(lines[2], "0,41.5,22");
  assert.equal(lines[3], "1,43.25,22");
});

test("metadata rides as comment lines, and columns can be chosen", () => {
  const csv = traceToCsv([{ a: 1, bW: 2 }], { meta: { twin: "X", scenario: "one\ntwo" }, columns: ["bW"] });
  assert.equal(csv, "# twin: X\r\n# scenario: one two\r\nb_w [W]\r\n2\r\n");
});

test("null and missing values are empty fields; an empty trace is a bare header", () => {
  assert.equal(traceToCsv([{ a: 1, b: null }, { a: 2 }]), "a,b\r\n1,\r\n2,\r\n");
  assert.equal(traceToCsv([]), "\r\n");
});

test("a 1,000-row trace parses back to the same numbers", () => {
  let seed = 7;
  const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
  const trace = Array.from({ length: 1000 }, (_, i) => ({
    t: i,
    fanPowerW: rnd() * 400,
    cpuTempC: 20 + rnd() * 80,
    tiny: rnd() * 1e-9,
    big: Math.round(rnd() * 1e15),
    third: i / 3,
    on: i % 2 === 0,
    regionTemps: { cpu: rnd() * 100 },
  }));
  const rows = parseCsv(traceToCsv(trace));
  assert.equal(rows.length, 1001);
  assert.deepEqual(rows[0], ["t", "fan_power_w [W]", "cpu_temp_c [°C]", "tiny", "big", "third", "on", "region_temps.cpu"]);
  trace.forEach((s, i) => {
    const r = rows[i + 1];
    assert.equal(Number(r[0]), s.t);
    assert.equal(Number(r[1]), s.fanPowerW);
    assert.equal(Number(r[2]), s.cpuTempC);
    assert.equal(Number(r[3]), s.tiny);
    assert.equal(Number(r[4]), s.big);
    assert.equal(Number(r[5]), s.third);
    assert.equal(r[6], s.on ? "true" : "false");
    assert.equal(Number(r[7]), s.regionTemps.cpu);
  });
});

test("the file is named for the twin and the scenario", () => {
  assert.equal(csvFileName("PhysicsXR", "fan-bill"), "PhysicsXR-fan-bill.csv");
  assert.equal(csvFileName("PhysicsXR", null), "PhysicsXR-custom.csv");
  assert.equal(csvFileName("Physics XR", "../../etc/passwd"), "Physics-XR-..-..-etc-passwd.csv");
});
