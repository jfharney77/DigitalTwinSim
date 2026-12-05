// The static fetch shim in a static build. `safe` and `queryName` are not
// exported, so the naming contract is checked where it matters: the URL
// apiFetch asks for must be the file scripts/build_static.py wrote. The
// fixture list is shared with ../test_static_naming.py and
// ../staticnaming.test.ts. docs/STATIC_HOSTING.md.
import { afterEach, describe, expect, it, vi } from "vitest";
import rawFixture from "../fixtures/static-naming.json";

type Fixture = {
  safe: { value: string; name: string }[];
  queryName: { query: Record<string, string>; name: string }[];
  bodyKey: { body: unknown; canonical: string; key: string }[];
  divergent: {
    safe: { value: string; python: string; browser: string; why: string }[];
    queryName: { query: Record<string, string>; python: string; browser: string; why: string }[];
    bodyKey: { body: unknown; python: { key: string }; browser: { key: string }; why: string }[];
  };
};
const fixture = rawFixture as unknown as Fixture;

const BASE = "https://twins.test/site/DellPowerStore/";
const INDEX_URL = `${BASE}api-static/index.json`;
type Index = { get: Record<string, string[]>; post: Record<string, string[]>; engine: boolean };
type Shim = typeof import("../../src/staticApi.ts");

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

/** A fresh copy of the module in a static build, over a recorded fetch. */
async function loadStatic(
  index: Index | null,
  respond: (url: string) => Response = (url) => json({ from: url }),
): Promise<{ shim: Shim; asked: string[] }> {
  vi.resetModules(); // the module caches the index, the worker and the engine's answers
  const asked: string[] = [];
  vi.stubGlobal("fetch", async (input: unknown) => {
    const url = String(input);
    if (url === INDEX_URL) return index === null ? new Response("no", { status: 404 }) : json(index);
    asked.push(url);
    return respond(url);
  });
  const shim = await import("../../src/staticApi.ts");
  return { shim, asked };
}

const qs = (query: Record<string, string>) => {
  const text = new URLSearchParams(query).toString();
  return text ? `?${text}` : "";
};

afterEach(() => {
  document.getElementById("twin-static-engine-note")?.remove();
});

describe("GET snapshot names", () => {
  it("asks for the file build_static.py wrote, for every fixture query", async () => {
    expect(fixture.queryName.length).toBeGreaterThanOrEqual(10);
    const get: Index["get"] = {};
    fixture.queryName.forEach((c, i) => (get[`/api/q${i}`] = Object.keys(c.query)));
    const { shim, asked } = await loadStatic({ get, post: {}, engine: false });
    expect(shim.isStatic).toBe(true);
    for (const [i, c] of fixture.queryName.entries()) {
      asked.length = 0;
      const r = await shim.apiFetch(`/api/q${i}${qs(c.query)}`);
      expect(r.status).toBe(200);
      expect(asked).toEqual([`${BASE}api-static/q${i}/${c.name}.json`]);
    }
  });

  it("sanitizes a value and a key the way build_static.safe does, for every fixture string", async () => {
    expect(fixture.safe.length).toBeGreaterThanOrEqual(10);
    const get: Index["get"] = {};
    fixture.safe.forEach((c, i) => {
      get[`/api/v${i}`] = ["v"];
      get[`/api/k${i}`] = [c.value];
    });
    const { shim, asked } = await loadStatic({ get, post: {}, engine: false });
    for (const [i, c] of fixture.safe.entries()) {
      asked.length = 0;
      await shim.apiFetch(`/api/v${i}${qs({ v: c.value })}`);
      await shim.apiFetch(`/api/k${i}${qs({ [c.value]: "x" })}`);
      expect(asked).toEqual([
        `${BASE}api-static/v${i}/v-${c.name}.json`,
        `${BASE}api-static/k${i}/${c.name}-x.json`,
      ]);
    }
  });

  it("does not depend on the order the parameters were written in", async () => {
    const c = fixture.queryName.find((q) => Object.keys(q.query).length >= 3)!;
    const { shim, asked } = await loadStatic({
      get: { "/api/t": Object.keys(c.query) },
      post: {},
      engine: false,
    });
    const reversed = Object.fromEntries(Object.entries(c.query).reverse());
    await shim.apiFetch(`/api/t${qs(c.query)}`);
    await shim.apiFetch(`/api/t${qs(reversed)}`);
    expect(asked).toEqual([`${BASE}api-static/t/${c.name}.json`, `${BASE}api-static/t/${c.name}.json`]);
  });

  it("drops parameters the route never declared, as the backend would", async () => {
    const { shim, asked } = await loadStatic({
      get: { "/api/poweron": ["level", "scenario"], "/api/health": [] },
      post: {},
      engine: false,
    });
    await shim.apiFetch("/api/poweron?level=3&utm=x&scenario=psu-fault");
    await shim.apiFetch("/api/poweron?debug=1");
    await shim.apiFetch("/api/health?level=3");
    expect(asked).toEqual([
      `${BASE}api-static/poweron/level-3__scenario-psu-fault.json`,
      `${BASE}api-static/poweron/_.json`,
      `${BASE}api-static/health/_.json`,
    ]);
  });

  it("keeps nested paths and names the bare /api/ route _root", async () => {
    const { shim, asked } = await loadStatic({
      get: { "/api/labs/list": ["level"], "/api/": [] },
      post: {},
      engine: false,
    });
    await shim.apiFetch("/api/labs/list?level=1");
    await shim.apiFetch("/api/");
    expect(asked).toEqual([`${BASE}api-static/labs/list/level-1.json`, `${BASE}api-static/_root/_.json`]);
  });

  it("answers 404 JSON when the snapshot was not enumerated", async () => {
    const { shim } = await loadStatic(
      { get: { "/api/poweron": ["level"] }, post: {}, engine: true },
      () => new Response("missing", { status: 404 }),
    );
    const r = await shim.apiFetch("/api/poweron?level=7");
    expect(r.status).toBe(404);
    expect((await r.json()).detail).toContain("/api/poweron?level=7");
  });

  it("where Python disagrees today, the browser side is as recorded", async () => {
    const get: Index["get"] = {};
    fixture.divergent.safe.forEach((_, i) => (get[`/api/v${i}`] = ["v"]));
    fixture.divergent.queryName.forEach((c, i) => (get[`/api/q${i}`] = Object.keys(c.query)));
    const { shim, asked } = await loadStatic({ get, post: {}, engine: false });
    for (const [i, c] of fixture.divergent.safe.entries()) {
      asked.length = 0;
      await shim.apiFetch(`/api/v${i}${qs({ v: c.value })}`);
      expect(asked, c.why).toEqual([`${BASE}api-static/v${i}/v-${c.browser}.json`]);
      expect(c.browser).not.toBe(c.python);
    }
    for (const [i, c] of fixture.divergent.queryName.entries()) {
      asked.length = 0;
      await shim.apiFetch(`/api/q${i}${qs(c.query)}`);
      expect(asked, c.why).toEqual([`${BASE}api-static/q${i}/${c.browser}.json`]);
      expect(c.browser).not.toBe(c.python);
    }
  });

  // Real disagreements between staticApi.ts and scripts/build_static.py: the
  // browser would ask for a file the builder wrote under another name. Only
  // characters outside the Basic Multilingual Plane are affected, and no
  // scenario id or parameter in the repo has one. Skipped until one side
  // changes; the same cases are a strict xfail in ../test_static_naming.py.
  it.skip("safe agrees with build_static.safe outside the Basic Multilingual Plane", async () => {
    const get: Index["get"] = {};
    fixture.divergent.safe.forEach((_, i) => (get[`/api/v${i}`] = ["v"]));
    const { shim, asked } = await loadStatic({ get, post: {}, engine: false });
    for (const [i, c] of fixture.divergent.safe.entries()) {
      asked.length = 0;
      await shim.apiFetch(`/api/v${i}${qs({ v: c.value })}`);
      expect(asked, c.why).toEqual([`${BASE}api-static/v${i}/v-${c.python}.json`]);
    }
  });

  it.skip("queryName sorts keys the way build_static.query_name does outside the Basic Multilingual Plane", async () => {
    const get: Index["get"] = {};
    fixture.divergent.queryName.forEach((c, i) => (get[`/api/q${i}`] = Object.keys(c.query)));
    const { shim, asked } = await loadStatic({ get, post: {}, engine: false });
    for (const [i, c] of fixture.divergent.queryName.entries()) {
      asked.length = 0;
      await shim.apiFetch(`/api/q${i}${qs(c.query)}`);
      expect(asked, c.why).toEqual([`${BASE}api-static/q${i}/${c.python}.json`]);
    }
  });
});

describe("prebaked POST names", () => {
  it("finds every fixture body under the key static_dispatch.body_key gave it", async () => {
    const keys = fixture.bodyKey.map((c) => c.key);
    const { shim, asked } = await loadStatic({ get: {}, post: { "/api/simulate": keys }, engine: false });
    for (const c of fixture.bodyKey) {
      expect(shim.bodyKey(c.body)).toBe(c.key);
      asked.length = 0;
      const r = await shim.apiFetch("/api/simulate", { method: "POST", body: JSON.stringify(c.body) });
      expect(r.status).toBe(200);
      expect(asked).toEqual([`${BASE}api-static/_post/simulate/${c.key}.json`]);
    }
  });

  it("a body that was not prebaked is not fetched; with no engine it is a 404", async () => {
    const { shim, asked } = await loadStatic({ get: {}, post: { "/api/simulate": ["00000000"] }, engine: false });
    const r = await shim.apiFetch("/api/simulate", { method: "POST", body: '{"loadPct":21}' });
    expect(asked).toEqual([]);
    expect(r.status).toBe(404);
    expect((await r.json()).detail).toBe("POST /api/simulate is not available on the hosted site");
  });

  it("a GET the index does not list, with no engine, is a 404 and fetches nothing", async () => {
    const { shim, asked } = await loadStatic({ get: {}, post: {}, engine: false });
    const r = await shim.apiFetch("/api/sessions/abc");
    expect(asked).toEqual([]);
    expect(r.status).toBe(404);
  });
});

describe("the in-browser engine", () => {
  type Posted = { id: number; cfg: { pyodideUrl: string; bundleUrl: string }; method: string; path: string; query: string; body: string | null };
  class FakeWorker {
    static made: FakeWorker[] = [];
    posted: Posted[] = [];
    onmessage: ((e: { data: unknown }) => void) | null = null;
    onerror: ((e: { message: string }) => void) | null = null;
    constructor(public url: string) {
      FakeWorker.made.push(this);
    }
    postMessage(m: Posted) {
      this.posted.push(m);
    }
  }
  const note = () => document.getElementById("twin-static-engine-note");

  async function withEngine(index: Partial<Index> = {}) {
    FakeWorker.made = [];
    const loaded = await loadStatic({ get: {}, post: {}, engine: true, ...index });
    vi.stubGlobal("Worker", FakeWorker);
    vi.spyOn(URL, "createObjectURL").mockImplementation(() => "blob:fake");
    return loaded;
  }
  const posted = async (n: number) => {
    await vi.waitFor(() => expect(FakeWorker.made[0]?.posted.length).toBe(n));
    return FakeWorker.made[0];
  };

  // jsdom has no URL.createObjectURL to spy on.
  if (!("createObjectURL" in URL)) (URL as unknown as { createObjectURL: unknown }).createObjectURL = () => "";

  it("sends an unbaked POST to the worker and returns its status and body", async () => {
    const { shim, asked } = await withEngine({ post: { "/api/simulate": [] } });
    const pending = shim.apiFetch("/api/simulate?level=2", { method: "POST", body: '{"loadPct":21}' });
    const w = await posted(1);
    expect(w.posted[0]).toMatchObject({
      id: 1,
      method: "POST",
      path: "/api/simulate",
      query: '{"level":"2"}',
      body: '{"loadPct":21}',
      cfg: { bundleUrl: `${BASE}py/bundle.zip` },
    });
    expect(w.posted[0].cfg.pyodideUrl).toMatch(/^https:\/\/.+\/$/);
    w.onmessage!({ data: { id: 1, result: '{"status":422,"body":{"detail":"loadPct too high"}}' } });
    const r = await pending;
    expect(r.status).toBe(422);
    expect(await r.json()).toEqual({ detail: "loadPct too high" });
    expect(asked).toEqual([]);
  });

  it("asks the engine once for the same request, and again for a different body", async () => {
    const { shim } = await withEngine();
    const first = shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":1}' });
    const w = await posted(1);
    w.onmessage!({ data: { id: 1, result: '{"status":200,"body":{"n":1}}' } });
    expect(await (await first).json()).toEqual({ n: 1 });
    const again = await shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":1}' });
    expect(await again.json()).toEqual({ n: 1 });
    expect(w.posted.length).toBe(1);
    const other = shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":2}' });
    await posted(2);
    w.onmessage!({ data: { id: 2, result: '{"status":200,"body":{"n":2}}' } });
    expect(await (await other).json()).toEqual({ n: 2 });
    expect(FakeWorker.made.length).toBe(1);
  });

  it("shows a status notice while Python loads and removes it at the first answer", async () => {
    const { shim } = await withEngine();
    const pending = shim.apiFetch("/api/simulate", { method: "POST", body: "{}" });
    const w = await posted(1);
    expect(note()).toBeNull();
    w.onmessage!({ data: { progress: "Starting Python" } });
    expect(note()?.getAttribute("role")).toBe("status");
    expect(note()?.textContent).toContain("Starting Python");
    w.onmessage!({ data: { progress: "Loading pydantic" } });
    expect(document.querySelectorAll("#twin-static-engine-note").length).toBe(1);
    expect(note()?.textContent).toContain("Loading pydantic");
    w.onmessage!({ data: { id: 1, result: '{"status":200,"body":null}' } });
    await pending;
    expect(note()).toBeNull();
    // Once it has answered, later progress messages stay quiet.
    w.onmessage!({ data: { progress: "Loading pydantic" } });
    expect(note()).toBeNull();
  });

  it("an engine error rejects the request; a worker that cannot start rejects all of them and says so", async () => {
    const { shim } = await withEngine();
    const failing = shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":1}' });
    const w = await posted(1);
    w.onmessage!({ data: { id: 1, error: "ZeroDivisionError" } });
    await expect(failing).rejects.toThrow("ZeroDivisionError");
    const a = shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":2}' });
    const b = shim.apiFetch("/api/simulate", { method: "POST", body: '{"a":3}' });
    await posted(3);
    w.onerror!({ message: "script failed to load" });
    await expect(a).rejects.toThrow("script failed to load");
    await expect(b).rejects.toThrow("script failed to load");
    expect(note()?.textContent).toContain("could not start");
  });

  it("warmEngine starts the download only when the site has an engine", async () => {
    const cold = await loadStatic({ get: {}, post: {}, engine: false });
    FakeWorker.made = [];
    vi.stubGlobal("Worker", FakeWorker);
    cold.shim.warmEngine();
    await new Promise((r) => setTimeout(r, 20));
    expect(FakeWorker.made.length).toBe(0);

    const { shim } = await withEngine();
    shim.warmEngine();
    const w = await posted(1);
    expect(w.posted[0]).toMatchObject({ method: "GET", path: "/api/health", query: "{}", body: null });
  });
});

describe("links and assets on the hosted site", () => {
  it("resolves public assets and sibling twins under the site's sub-path", async () => {
    const { shim } = await loadStatic({ get: {}, post: {}, engine: false });
    expect(shim.assetUrl("/photo.webp")).toBe(`${BASE}photo.webp`);
    expect(shim.assetUrl("photo.webp")).toBe("photo.webp");
    expect(shim.assetUrl("//cdn.test/x.png")).toBe("//cdn.test/x.png");
    expect(shim.assetUrl("https://cdn.test/x.png")).toBe("https://cdn.test/x.png");
    expect(shim.hostedHref("DellIR7000", 5182)).toBe("https://twins.test/site/DellIR7000/");
    expect(shim.hostedHref("DellIR7000", 5182, "#tour/heat-balance")).toBe(
      "https://twins.test/site/DellIR7000/#tour/heat-balance",
    );
  });

  it("leaves anything that is not /api/ to fetch", async () => {
    const { shim, asked } = await loadStatic({ get: {}, post: {}, engine: false });
    await shim.apiFetch("thumb.svg");
    await shim.apiFetch("https://other.test/api/x");
    expect(asked).toEqual(["thumb.svg", "https://other.test/api/x"]);
  });

  it("says what to run when the index is missing", async () => {
    const { shim } = await loadStatic(null);
    await expect(shim.apiFetch("/api/health")).rejects.toThrow(/build_static\.py/);
  });

  it("exposes apiFetch and bodyKey on window.__twinStatic for the parity check", async () => {
    const { shim } = await loadStatic({ get: {}, post: {}, engine: false });
    const handle = (window as unknown as { __twinStatic?: Shim }).__twinStatic;
    expect(handle?.bodyKey).toBe(shim.bodyKey);
    expect(handle?.apiFetch).toBe(shim.apiFetch);
  });
});
