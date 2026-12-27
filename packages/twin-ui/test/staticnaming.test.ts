// The browser third of the static file-naming contract, for the one function
// staticApi.ts exports: bodyKey. The fixture list is shared with
// test_static_naming.py (build_static.py and twinkit/static_dispatch.py) and
// with dom/staticApi.test.ts, which reaches the unexported safe/queryName
// through the URLs apiFetch asks for. docs/STATIC_HOSTING.md.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { apiFetch, assetUrl, bodyKey, hostedHref, isStatic } from "../src/staticApi.ts";

type BodyCase = { body: unknown; canonical: string; key: string };
type Divergent = {
  body: unknown;
  python: { canonical: string; key: string };
  browser: { canonical: string; key: string };
  why: string;
};
const fixture = JSON.parse(
  readFileSync(new URL("./fixtures/static-naming.json", import.meta.url), "utf8"),
) as { bodyKey: BodyCase[]; divergent: { bodyKey: Divergent[] } };

test("bodyKey gives the shared name for every fixture body", () => {
  assert.ok(fixture.bodyKey.length >= 10);
  for (const c of fixture.bodyKey) assert.equal(bodyKey(c.body), c.key, c.canonical);
});

test("bodyKey does not depend on key order, at any depth", () => {
  const shuffle = (v: unknown): unknown => {
    if (Array.isArray(v)) return v.map(shuffle);
    if (v && typeof v === "object") {
      const out: Record<string, unknown> = {};
      for (const k of Object.keys(v).reverse()) out[k] = shuffle((v as Record<string, unknown>)[k]);
      return out;
    }
    return v;
  };
  for (const c of fixture.bodyKey) assert.equal(bodyKey(shuffle(c.body)), c.key, c.canonical);
});

test("bodyKey ignores undefined fields, as JSON.stringify does, and keeps null", () => {
  assert.equal(bodyKey({ a: 1, b: undefined }), bodyKey({ a: 1 }));
  assert.notEqual(bodyKey({ a: 1, b: null }), bodyKey({ a: 1 }));
});

test("bodyKey is eight lower-case hex digits and separates near bodies", () => {
  const keys = fixture.bodyKey.map((c) => bodyKey(c.body));
  for (const k of keys) assert.match(k, /^[0-9a-f]{8}$/);
  assert.equal(new Set(keys).size, keys.length);
  assert.notEqual(bodyKey({ loadPct: 21 }), bodyKey({ loadPct: 12 }));
  assert.notEqual(bodyKey([1, 2]), bodyKey([2, 1])); // array order is data
});

test("where Python disagrees today, the browser side is as recorded", () => {
  for (const c of fixture.divergent.bodyKey) {
    assert.equal(bodyKey(c.body), c.browser.key, c.why);
    assert.notEqual(c.browser.key, c.python.key);
  }
});

// Real disagreements between staticApi.ts and twinkit/static_dispatch.py.
// A prebaked POST body that hits one is never found by the browser: it falls
// through to the in-browser engine, so the cost is the Pyodide download, not
// a wrong answer. Marked todo until one side is changed; the same cases are a
// strict xfail in test_static_naming.py.
for (const c of fixture.divergent.bodyKey) {
  test(
    `bodyKey agrees with static_dispatch.body_key for ${c.browser.canonical}`,
    { todo: c.why },
    () => {
      assert.equal(bodyKey(c.body), c.python.key);
    },
  );
}

test("outside a static build the shim is plain fetch and plain paths", async () => {
  assert.equal(isStatic, false);
  assert.equal(assetUrl("/photo.webp"), "/photo.webp");
  assert.equal(hostedHref("DellIR7000", 5182), "http://localhost:5182/");
  assert.equal(hostedHref("DellIR7000", 5182, "#tour/heat-balance"), "http://localhost:5182/#tour/heat-balance");
  const seen: unknown[][] = [];
  const real = globalThis.fetch;
  globalThis.fetch = (async (...args: unknown[]) => {
    seen.push(args);
    return new Response("{}");
  }) as typeof fetch;
  try {
    const init = { method: "POST", body: "{}" };
    await apiFetch("/api/simulate?level=3", init);
    assert.deepEqual(seen, [["/api/simulate?level=3", init]]);
  } finally {
    globalThis.fetch = real;
  }
});
