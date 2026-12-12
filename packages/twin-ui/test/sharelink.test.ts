// DCI-080: a run in the URL hash. Round trips of every physics app's default
// request (fixtures/physics-runs.json, from each app's own Scenario()), and
// every way a link can be wrong: truncated, corrupted, oversize, the wrong
// version, a payload that inflates without end.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { deflateRawSync } from "node:zlib";
import {
  MAX_BODY_BYTES, MAX_PAYLOAD_CHARS, RunTooLarge,
  decodeRun, decodeRunDetailed, encodeRun, isRunHash, runKey, sameTopLevelShape,
} from "../src/shareLink.ts";

const RUNS = JSON.parse(
  readFileSync(new URL("./fixtures/physics-runs.json", import.meta.url), "utf8"),
) as Record<string, { body: Record<string, unknown> }>;

const b64url = (b: Uint8Array) => Buffer.from(b).toString("base64url");
const reason = async (hash: string) => {
  const r = await decodeRunDetailed(hash);
  return r.ok ? "ok" : r.reason;
};

test("every physics app's default request survives the round trip", async () => {
  assert.equal(Object.keys(RUNS).length, 17);
  for (const [twin, { body }] of Object.entries(RUNS)) {
    const hash = await encodeRun({ v: 1, body, t: 37, sel: "cpu-0" });
    assert.match(hash, /^#run=1\.[A-Za-z0-9_-]+&t=37&sel=cpu-0$/, twin);
    assert.ok(hash.length < 2000, `${twin}: ${hash.length} characters`);
    assert.deepEqual(await decodeRun(hash), { v: 1, body, t: 37, sel: "cpu-0" }, twin);
  }
});

test("null, false, zero, empty lists and non-ASCII text all come back", async () => {
  const body = { flash: null, warmStart: false, n: 0, events: [], note: "40 °C · µs", deep: { a: [{ b: null }] } };
  assert.deepEqual((await decodeRun(await encodeRun({ v: 1, body })))?.body, body);
});

test("the same body gives the same link whatever its key order", async () => {
  const a = { config: { psuCount: 6, redundancy: "grid" }, durationS: 900, events: [{ atS: 5, action: "kill-fan" }] };
  const b = { events: [{ action: "kill-fan", atS: 5 }], durationS: 900, config: { redundancy: "grid", psuCount: 6 } };
  assert.equal(await encodeRun({ v: 1, body: a }), await encodeRun({ v: 1, body: b }));
  assert.equal(runKey(a), runKey(b));
});

test("t and sel are optional, and a sel that is not a region id is left out", async () => {
  assert.match(await encodeRun({ v: 1, body: {} }), /^#run=1\.[A-Za-z0-9_-]+$/);
  assert.match(await encodeRun({ v: 1, body: {}, t: 0 }), /&t=0$/);
  assert.doesNotMatch(await encodeRun({ v: 1, body: {}, sel: "<img src=x>" }), /sel/);
  await assert.rejects(encodeRun({ v: 1, body: {}, t: -1 }), RangeError);
  await assert.rejects(encodeRun({ v: 1, body: {}, t: 1.5 }), RangeError);
});

test("existing hash forms are not run links", async () => {
  for (const h of ["", "#", "#scenario=fan-bill", "#scenario=fan-bill&t=900", "#scenario=x&day=3", "#scenario=x&h=4",
    "#scenario=x&tail=pk&c2=1.5", "#lab=spread-the-heat", "#labs", "#phase=verify", "#step=3", "#tour",
    "#checkpoint=2", "#scenario=x&run=1.abc"]) {
    assert.equal(isRunHash(h), false, h);
    assert.equal(await decodeRun(h), null, h);
    assert.equal(await reason(h), "not-a-run", h);
  }
  assert.equal(isRunHash("#run=1.abc"), true);
});

test("truncated and corrupted links return null", async () => {
  const good = await encodeRun({ v: 1, body: RUNS.PhysicsMX7000.body, t: 3 });
  const payload = good.slice("#run=1.".length, good.indexOf("&"));
  const bad = [
    "#run=", "#run=1", "#run=1.", "#run=.abc", "#run=one.abc",
    `#run=1.${payload.slice(0, 20)}`,                      // cut short
    `#run=1.${payload.slice(0, -6)}`,
    `#run=1.${payload.slice(0, 30)}AAAA${payload.slice(34)}`, // bytes changed
    `#run=1.${payload}!`,                                   // not base64url
    `#run=1.${payload}=`,
    `#run=1.${b64url(deflateRawSync(Buffer.from("not json")))}`,
    `#run=1.${b64url(deflateRawSync(Buffer.from("[1,2,3]")))}`,  // not an object
    `#run=1.${b64url(deflateRawSync(Buffer.from("null")))}`,
    `#run=1.${b64url(deflateRawSync(Buffer.from([0xff, 0xfe, 0x7b])))}`, // not UTF-8
    `#run=1u.${b64url(Buffer.from("{oops"))}`,
    `#run=1.${payload}&t=-1`, `#run=1.${payload}&t=1.5`, `#run=1.${payload}&t=`, `#run=1.${payload}&t=1e3`,
    `#run=1.${payload}&t=1&t=2`, `#run=1.${payload}&t=9999999999999999999`,
    `#run=1.${payload}&sel=CPU`, `#run=1.${payload}&sel=<script>`, `#run=1.${payload}&sel=${"a".repeat(41)}`,
    `#run=1.${payload}&x=1`,
  ];
  for (const h of bad) {
    assert.equal(await decodeRun(h), null, h.slice(0, 60));
    assert.equal(await reason(h), "malformed", h.slice(0, 60));
  }
});

test("a wrong version is told apart from a broken link", async () => {
  const payload = b64url(deflateRawSync(Buffer.from("{}")));
  assert.equal(await reason(`#run=1.${payload}`), "ok");
  assert.equal(await reason(`#run=2.${payload}`), "version");
  assert.equal(await reason(`#run=0.${payload}`), "version");
  assert.equal(await reason(`#run=2u.${payload}`), "version");
  assert.equal(await decodeRun(`#run=2.${payload}`), null);
});

test("an oversize payload is refused before it is decoded", async () => {
  assert.equal(await reason(`#run=1.${"A".repeat(MAX_PAYLOAD_CHARS + 1)}`), "oversize");
  // At the limit the text is decoded (and is not a run), so the cap is exact.
  assert.equal(await reason(`#run=1.${"A".repeat(MAX_PAYLOAD_CHARS)}`), "malformed");
});

test("a deflate bomb stops at the cap", async () => {
  // 5 MB of one byte deflates to about 5 kB; base64url is under the cap.
  const bomb = b64url(deflateRawSync(Buffer.alloc(5 * 1024 * 1024, 0x20), { level: 9 }));
  assert.ok(bomb.length <= MAX_PAYLOAD_CHARS, `${bomb.length}`);
  const before = process.memoryUsage().arrayBuffers;
  const started = performance.now();
  assert.equal(await reason(`#run=1.${bomb}`), "oversize");
  assert.ok(performance.now() - started < 2000);
  assert.ok(process.memoryUsage().arrayBuffers - before < 2 * 1024 * 1024);
  // A body one byte over the cap, valid JSON, is refused the same way.
  const over = JSON.stringify({ pad: "x".repeat(MAX_BODY_BYTES) });
  assert.equal(await reason(`#run=1.${b64url(deflateRawSync(Buffer.from(over)))}`), "oversize");
});

test("a run too long for a link is refused when the link is made", async () => {
  let seed = 3;
  const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed; };
  const events = Array.from({ length: 4000 }, () => ({ atS: rnd(), action: `a${rnd()}`, index: rnd() }));
  await assert.rejects(encodeRun({ v: 1, body: { events } }), RunTooLarge);
  await assert.rejects(encodeRun({ v: 1, body: { pad: "x".repeat(MAX_BODY_BYTES + 1) } }), RunTooLarge);
});

test("without CompressionStream the body rides uncompressed under the same caps", async () => {
  const g = globalThis as Record<string, unknown>;
  const saved = g.CompressionStream;
  g.CompressionStream = undefined;
  try {
    const body = RUNS.PhysicsCDU.body;
    const hash = await encodeRun({ v: 1, body, t: 2 });
    assert.match(hash, /^#run=1u\./);
    assert.deepEqual(await decodeRun(hash), { v: 1, body, t: 2 });
    assert.equal(await reason(`#run=1u.${b64url(Buffer.alloc(MAX_BODY_BYTES + 1, 0x20)).slice(0, MAX_PAYLOAD_CHARS)}`), "malformed");
  } finally {
    g.CompressionStream = saved;
  }
});

test("the top-level shape check keeps a body the app could not hold out", () => {
  const template = { config: { a: 1 }, workload: { loads: [] }, durationS: 900, events: [], flash: null, warmStart: false };
  assert.equal(sameTopLevelShape(template, { ...template }), true);
  assert.equal(sameTopLevelShape(template, { ...template, flash: { model: "x" }, extra: 1 }), true);
  // Nested fields may be left out (the apps omit some at their defaults).
  assert.equal(sameTopLevelShape(template, { ...template, config: {} }), true);
  assert.equal(sameTopLevelShape(template, {}), false);
  assert.equal(sameTopLevelShape(template, { ...template, config: null }), false);
  assert.equal(sameTopLevelShape(template, { ...template, config: [] }), false);
  assert.equal(sameTopLevelShape(template, { ...template, events: {} }), false);
  assert.equal(sameTopLevelShape(template, { ...template, durationS: "900" }), false);
  assert.equal(sameTopLevelShape(template, { ...template, warmStart: undefined }), false);
  assert.equal(sameTopLevelShape(template, [template]), false);
  assert.equal(sameTopLevelShape(null, template), false);
});
