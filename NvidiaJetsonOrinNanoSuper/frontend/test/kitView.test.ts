// DCI-141: KitView itself, rendered to markup. The component is bundled with
// esbuild (the one vite uses) and rendered with react-dom/server, so these
// run under `node --test` with no browser. What they pin: without `state` the
// map draws none of the new layers, and with it the new layers are the only
// difference.
import { before, test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import type { KitAnatomy, ModeState, PowerMode } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/kit.json", import.meta.url), "utf8"),
) as { modes: PowerMode[]; healthy: ModeState[]; anatomy: KitAnatomy };

const FRONTEND = fileURLToPath(new URL("..", import.meta.url));

type Props = {
  anatomy: KitAnatomy;
  active?: Set<string>;
  state?: ModeState | null;
  modes?: PowerMode[];
};
let render: (props: Props) => string;

before(async () => {
  const dir = mkdtempSync(join(tmpdir(), "kitview-"));
  const outfile = join(dir, "kitview.cjs");
  try {
    await build({
      stdin: {
        contents: [
          'export { KitView } from "./src/components/KitView.tsx";',
          'export { renderToStaticMarkup } from "react-dom/server";',
          'export { createElement } from "react";',
        ].join("\n"),
        resolveDir: FRONTEND,
        loader: "ts",
      },
      bundle: true,
      format: "cjs",
      platform: "node",
      jsx: "automatic",
      loader: { ".css": "empty" },
      outfile,
      logLevel: "error",
    });
    const m = createRequire(import.meta.url)(outfile);
    render = (props) => m.renderToStaticMarkup(m.createElement(m.KitView, props));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

function step(phase: string): ModeState {
  const found = FX.healthy.find((s) => s.phase === phase);
  assert.ok(found, `no ${phase} step`);
  return found;
}

function withStep(s: ModeState): string {
  return render({ anatomy: FX.anatomy, active: new Set(s.activeRegions), state: s, modes: FX.modes });
}

// Remove every <g class="clock-bars ..."> and <g class="watt-bucket"> group,
// nested groups included.
function withoutGlyphs(svg: string): string {
  let out = svg;
  for (;;) {
    const start = out.search(/<g class="(clock-bars|watt-bucket)[ "]/);
    if (start < 0) return out;
    let depth = 0;
    let i = start;
    for (;;) {
      const open = out.indexOf("<g", i);
      const close = out.indexOf("</g>", i);
      assert.ok(close >= 0, "unbalanced group");
      if (open >= 0 && open < close) {
        depth += 1;
        i = open + 2;
      } else {
        depth -= 1;
        i = close + 4;
        if (depth === 0) break;
      }
    }
    out = out.slice(0, start) + out.slice(i);
  }
}

function attr(tag: string, name: string): string {
  const m = tag.match(new RegExp(` ${name}="([^"]*)"`));
  assert.ok(m, `no ${name} on ${tag}`);
  return m[1];
}

function tags(svg: string, cls: string): string[] {
  return svg.match(new RegExp(`<rect class="${cls}"[^>]*>`, "g")) ?? [];
}

function group(svg: string, mode: string): string {
  const start = svg.indexOf(`data-mode="${mode}"`);
  assert.ok(start >= 0, `no clock bars for ${mode}`);
  const next = svg.indexOf('<g class="clock-bars', start);
  const end = svg.indexOf('<g class="watt-bucket"', start);
  const stops = [next, end, svg.length].filter((n) => n >= 0);
  return svg.slice(start, Math.min(...stops));
}

test("without state the map draws no bars and no bucket", () => {
  for (const props of [
    { anatomy: FX.anatomy },
    { anatomy: FX.anatomy, modes: FX.modes },
    { anatomy: FX.anatomy, state: null, modes: FX.modes },
    { anatomy: FX.anatomy, state: step("high") },
  ]) {
    const svg = render(props);
    assert.ok(!svg.includes("clock-bar"));
    assert.ok(!svg.includes("watt-bucket"));
    assert.ok(!svg.includes("<defs"));
    assert.equal(svg, render({ anatomy: FX.anatomy }));
  }
});

test("with state, the new layers are the only difference", () => {
  for (const s of FX.healthy) {
    const active = new Set(s.activeRegions);
    const plain = render({ anatomy: FX.anatomy, active });
    const drawn = withStep(s);
    assert.notEqual(drawn, plain, `step ${s.step}`);
    assert.equal(withoutGlyphs(drawn), plain, `step ${s.step}`);
  }
});

test("on the 25 W working step the 25 W row is lit and its CPU bar is shorter than the 15 W row's", () => {
  const svg = withStep(step("high"));
  assert.ok(svg.includes('class="clock-bars clock-bars-lit" data-mode="mode-25w"'));
  assert.equal((svg.match(/clock-bars-lit/g) ?? []).length, 1);
  assert.equal((svg.match(/clock-bars-unlit/g) ?? []).length, 2);
  const width = (mode: string, column: string) =>
    Number(attr(tags(group(svg, mode), `clock-bar clock-bar-${column}`)[0], "width"));
  assert.ok(width("mode-25w", "cpu") < width("mode-15w", "cpu"));
  assert.ok(width("mode-25w", "gpu") > width("mode-15w", "gpu"));
  assert.ok(width("mode-25w", "memory") > width("mode-15w", "memory"));
  // The widths are in proportion to the caps: 1,344 against 1,497.6 MHz.
  const ratio = width("mode-25w", "cpu") / width("mode-15w", "cpu");
  assert.ok(Math.abs(ratio - 1344 / 1497.6) < 1e-9);
  assert.ok(group(svg, "mode-maxn").includes(">no budget<"));
});

test("on the 25 W working step the bucket is filled to 24 of 25 W with 1.0 W hatched", () => {
  const svg = withStep(step("high"));
  assert.ok(svg.includes('<g class="watt-bucket" data-budget="25"'));
  assert.ok(svg.includes('class="bucket-rim-label"'));
  assert.match(svg, /class="bucket-rim-label"[^>]*>25 W<\/text>/);
  const segs = ["cpu", "gpu", "memory", "soc"].map((c) => tags(svg, `bucket-segment bucket-segment-${c}`)[0]);
  assert.deepEqual(segs.map((t) => attr(t, "data-watts")), ["3.5", "14.0", "3.5", "3.0"]);
  const head = tags(svg, "bucket-headroom")[0];
  assert.equal(attr(head, "data-watts"), "1.0");
  assert.match(attr(head, "fill"), /^url\(#/);
  // Heights are watts on one scale: the segments and the headroom fill the
  // bucket from its floor to its rim, with nothing left over.
  const h = (t: string) => Number(attr(t, "height"));
  const perWatt = h(segs[1]) / 14;
  const total = segs.reduce((t, s) => t + h(s), 0);
  assert.ok(Math.abs(total - 24 * perWatt) < 1e-9);
  assert.ok(Math.abs(h(head) - 1 * perWatt) < 1e-9);
  // Stacked bottom-up with no gap: each segment's top is the next one's bottom.
  const y = (t: string) => Number(attr(t, "y"));
  for (let i = 0; i < segs.length - 1; i++) {
    assert.ok(Math.abs(y(segs[i]) - (y(segs[i + 1]) + h(segs[i + 1]))) < 1e-9);
  }
  assert.ok(Math.abs(y(head) + h(head) - y(segs[3])) < 1e-9);
  assert.ok(svg.includes("split illustrative"));
});

test("the 15 W rim sits lower than the 25 W rim on the same scale", () => {
  const rimY = (s: ModeState) => Number(attr(tags(withStep(s), "bucket-rim")[0], "y"));
  assert.ok(rimY(step("low")) > rimY(step("high")));
  assert.match(withStep(step("low")), /class="bucket-rim-label"[^>]*>15 W<\/text>/);
});

test("the off step draws the rows' bars, none lit, and no bucket", () => {
  const svg = withStep(step("off"));
  assert.equal((svg.match(/clock-bars-unlit/g) ?? []).length, 3);
  assert.ok(!svg.includes("clock-bars-lit"));
  assert.ok(!svg.includes("watt-bucket"));
});
