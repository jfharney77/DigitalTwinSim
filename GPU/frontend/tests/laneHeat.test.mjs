// DCI-003: the afterglow is a pure function of (trace, cursor).
// Run from GPU/frontend:  node --test tests/laneHeat.test.mjs
// (laneHeat.ts is compiled on the fly with the TypeScript already installed.)
import assert from "node:assert/strict";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";
import { test } from "node:test";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ts = require("typescript");
const src = readFileSync(join(here, "..", "src", "laneHeat.ts"), "utf8");
const js = ts
  .transpileModule(src, {
    compilerOptions: { module: "ESNext", target: "ES2020" },
  })
  .outputText // the hook is not under test; stub its React imports
  .replace(/import \{[^}]*\} from "react";/, "const useMemo = null, useRef = null;");
const out = join(mkdtempSync(join(tmpdir(), "laneheat-")), "laneHeat.mjs");
writeFileSync(out, js);
const H = await import(pathToFileURL(out).href);

// A deterministic pseudo-trace: no Math.random, so a failure reproduces.
function makeTrace(states, lanes, seed = 7) {
  let x = seed;
  const next = () => (x = (x * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
  const kinds = ["loading", "computing", "wrote", "mma"];
  return Array.from({ length: states }, () => ({
    gpu: null,
    coreState: Array.from({ length: lanes }, () =>
      next() < 0.2 ? kinds[Math.floor(next() * kinds.length)] : "idle",
    ),
  }));
}

const LANES = 32;
const PER_SM = 8;

test("heat matches the definition: max of decay^(c-s) over the window", () => {
  const trace = makeTrace(40, LANES);
  const W = H.TRAIL_WINDOW;
  const d = H.TRAIL_DECAY;
  for (let c = 0; c < trace.length; c++) {
    const got = H.laneHeat(trace, c, LANES, PER_SM);
    for (let i = 0; i < LANES; i++) {
      let want = 0;
      for (let s = Math.max(0, c - W + 1); s <= c; s++) {
        if (trace[s].coreState[i] !== "idle") want = Math.max(want, d ** (c - s));
      }
      assert.ok(Math.abs(got.heat[i] - want) < 1e-12, `c=${c} lane=${i}`);
    }
  }
});

test("playing forward to c equals scrubbing straight to c", () => {
  const trace = makeTrace(60, LANES, 11);
  let last = H.lastActiveFromScratch(trace, 0, LANES);
  for (let c = 1; c < trace.length; c++) {
    last = H.advanceLastActive(last, trace, c);
    const forward = H.heatFromLastActive(last, trace, c, PER_SM);
    const jumped = H.laneHeat(trace, c, LANES, PER_SM);
    assert.deepEqual(forward, jumped, `cursor ${c}`);
  }
});

test("scrubbing back gives the glow that playing forward gave", () => {
  const trace = makeTrace(30, LANES, 3);
  const at12 = H.laneHeat(trace, 12, LANES, PER_SM);
  H.laneHeat(trace, 29, LANES, PER_SM); // go to the end
  assert.deepEqual(H.laneHeat(trace, 12, LANES, PER_SM), at12);
});

test("a lane active now has heat 1; one outside the window has none", () => {
  const idle = { gpu: null, coreState: Array(LANES).fill("idle") };
  const busy = { gpu: null, coreState: Array(LANES).fill("idle") };
  busy.coreState[5] = "wrote";
  const trace = [busy, ...Array(H.TRAIL_WINDOW + 2).fill(idle)];
  assert.equal(H.laneHeat(trace, 0, LANES, PER_SM).heat[5], 1);
  const one = H.laneHeat(trace, 1, LANES, PER_SM);
  assert.equal(one.heat[5], H.TRAIL_DECAY);
  assert.equal(one.lastState[5], "wrote");
  const edge = H.laneHeat(trace, H.TRAIL_WINDOW - 1, LANES, PER_SM);
  assert.ok(edge.heat[5] > 0);
  const gone = H.laneHeat(trace, H.TRAIL_WINDOW, LANES, PER_SM);
  assert.equal(gone.heat[5], 0);
  assert.equal(gone.lastState[5], null);
  assert.equal(gone.smHeat[0], 0);
});

test("a tile's glow stays inside one SM, and the SM bar keeps its peak", () => {
  const mk = (lanes) => {
    const cs = Array(LANES).fill("idle");
    for (const i of lanes) cs[i] = "computing";
    return { gpu: null, coreState: cs };
  };
  // SM 1 (lanes 8..15) works with 4 lanes, then 2, then SM 2 takes over.
  const trace = [mk([8, 9, 10, 11]), mk([8, 9]), mk([16, 17]), mk([])];
  const h = H.laneHeat(trace, 3, LANES, PER_SM);
  for (let i = 0; i < LANES; i++) {
    const sm = Math.floor(i / PER_SM);
    if (h.heat[i] > 0) assert.ok(sm === 1 || sm === 2, `lane ${i} glows`);
  }
  assert.deepEqual(h.smPeak, [0, 4, 2, 0]);
  assert.equal(h.smHeat[1], H.TRAIL_DECAY ** 2);
  assert.equal(h.smHeat[2], H.TRAIL_DECAY);
  assert.equal(h.smHeat[0], 0);
});

test("two dies: each die's heat counts only its own states", () => {
  const cs = (i) => {
    const a = Array(LANES).fill("idle");
    a[i] = "computing";
    return a;
  };
  const trace = [
    { gpu: 0, coreState: cs(1) },
    { gpu: 1, coreState: cs(2) },
    { gpu: null, coreState: Array(LANES).fill("idle") },
  ];
  const d0 = H.laneHeat(trace, 2, LANES, PER_SM, undefined, undefined, 0);
  const d1 = H.laneHeat(trace, 2, LANES, PER_SM, undefined, undefined, 1);
  assert.ok(d0.heat[1] > 0 && d0.heat[2] === 0);
  assert.ok(d1.heat[2] > 0 && d1.heat[1] === 0);
});

test("the largest die costs far less than a frame", () => {
  // B300: 160 SMs. 64 lanes per SM is at or above every profile's figure.
  const lanes = 160 * 64;
  const trace = makeTrace(200, lanes, 5);
  const t0 = performance.now();
  let last = H.lastActiveFromScratch(trace, 0, lanes);
  const cache = new Map();
  for (let c = 1; c < trace.length; c++) {
    last = H.advanceLastActive(last, trace, c);
    H.heatFromLastActive(last, trace, c, 64, undefined, undefined, null, cache);
  }
  const perStep = (performance.now() - t0) / (trace.length - 1);
  console.log(`laneHeat: ${perStep.toFixed(3)} ms per step at ${lanes} lanes`);
  assert.ok(perStep < 4, `${perStep} ms per step`); // a 50 fps frame is 20 ms
});
