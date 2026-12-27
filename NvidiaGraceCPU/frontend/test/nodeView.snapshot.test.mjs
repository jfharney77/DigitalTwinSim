// DCI-316: with `ledger` omitted NodeView draws what it drew before the watts
// layers were added. The saved markup in fixtures/nodeview_no_ledger.html was
// rendered from the component as it stood before that change; this test
// bundles today's component with esbuild, renders it with react-dom/server
// and compares. With `ledger` given, the four layers appear.
//
// Regenerate after a deliberate change to the plain map:
//     REGEN_SNAPSHOT=1 npm test
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";
import { build } from "esbuild";

const here = path.dirname(fileURLToPath(import.meta.url));
const SNAP = path.join(here, "fixtures", "nodeview_no_ledger.html");
const FX = JSON.parse(readFileSync(path.join(here, "fixtures", "watts.json"), "utf8"));

async function load(entry = path.join(here, "..", "src", "components", "NodeView.tsx")) {
  // Written beside this file so the bundle's bare imports (react, react-dom)
  // resolve through the repo's node_modules.
  const dir = mkdtempSync(path.join(here, ".bundle-"));
  const out = path.join(dir, "nodeview.mjs");
  const stub = path.join(dir, "entry.tsx");
  writeFileSync(
    stub,
    `export { NodeView } from ${JSON.stringify(entry)};\n` +
      `export { renderToStaticMarkup } from "react-dom/server";\n` +
      `export { createElement } from "react";\n`,
  );
  try {
    await build({
      entryPoints: [stub],
      outfile: out,
      bundle: true,
      format: "esm",
      platform: "node",
      jsx: "automatic",
      logLevel: "silent",
      banner: {
        js: 'import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url);',
      },
      alias: {
        "@twinsim/twin-ui": path.join(here, "..", "..", "..", "packages", "twin-ui", "src", "index.ts"),
      },
      loader: { ".css": "empty", ".png": "empty", ".svg": "empty" },
    });
    return await import(pathToFileURL(out).href);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

const anatomy = {
  ...FX.anatomy,
  regions: FX.anatomy.regions.map((r) => ({ ...r, description: "", photo: null })),
};
const load4 = FX.trace.find((s) => s.phase === "load");
const props = (s, extra = {}) => ({
  anatomy,
  active: new Set(s.activeRegions),
  rack: { racked: s.nodesRacked, online: s.nodesOnline, watts: s.rackWatts, budget: s.budgetWatts },
  ...extra,
});

function renderAll(m, extra) {
  // Three steps of the default trace: nothing lit, everything lit, and the
  // fault, so lit and unlit links and a partly online rack are all covered.
  return FX.trace
    .filter((s) => ["empty", "load", "fault"].includes(s.phase))
    .map((s) => m.renderToStaticMarkup(m.createElement(m.NodeView, props(s, extra ? extra(s) : {}))))
    .join("\n");
}

test("without ledger the map's markup is what it was before DCI-316", async () => {
  const m = await load(process.env.NODEVIEW_ENTRY);
  const html = renderAll(m) + "\n";
  if (process.env.REGEN_SNAPSHOT || !existsSync(SNAP)) writeFileSync(SNAP, html);
  assert.equal(html, readFileSync(SNAP, "utf8"));
  assert.ok(!html.includes("node-bank-tags"));
  assert.ok(html.includes("ONE MODULE · no DIMM slots"));
});

test("with ledger the four layers are drawn at full load", async () => {
  const m = await load();
  const html = m.renderToStaticMarkup(m.createElement(m.NodeView, props(load4, { ledger: load4 })));
  for (const cls of ["node-bands", "node-bank-tags", "node-ledger-strip", "node-rack-marks", "node-rack-gap"]) {
    assert.ok(html.includes(`class="${cls}"`), cls);
  }
  assert.equal(html.split('class="node-bank-tag"').length - 1, 4);
  assert.equal(html.split(">8 W<").length - 1, 4);
  assert.equal(html.split(">DIMMs 40 W<").length - 1, 4);
  assert.equal(html.split(">250 GB/s<").length - 1, 4);
  assert.ok(html.includes("cores 468 W · memory 32 W · rest 100 W · as DIMMs +128 W"));
  assert.ok(html.includes(">33 fit<") && html.includes(">27 with DIMMs<"));
  assert.ok(html.includes("6 nodes, 864 cores the slots would cost"));
  // The five thin lines per bank give way to one band each.
  assert.equal(html.split('class="node-band lit"').length - 1, 4);
  // The screen-reader names carry the watts.
  assert.ok(html.includes("8 W here, 40 W as DIMMs by the twin&#x27;s yardstick"));
});

test("with ledger on a step where the node is off, only empty bands are added", async () => {
  const m = await load();
  const s = FX.trace.find((x) => x.phase === "standby");
  const html = m.renderToStaticMarkup(m.createElement(m.NodeView, props(s, { ledger: s })));
  assert.ok(!html.includes('class="node-bank-tag"'));
  assert.ok(!html.includes("node-ledger-strip"));
  assert.ok(!html.includes("node-rack-marks"));
  assert.equal(html.split('class="node-band empty"').length - 1, 4);
});
