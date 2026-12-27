// Data-viz acceptance checks (future_enhancements/16, 14, 10 and 24), against
// one live component. Run through the wrapper, which starts and stops the
// servers:
//
//   e2e/run_check.sh viz NvidiaKyber800VDC DellIR7000 NvidiaMIG
//
// Nothing here is written per twin. What should be on the page comes from the
// component's trace response and its `viz` declaration, so the check follows
// the data:
//   - Timeline (14): one segment per trace step, in trace order; ArrowRight
//     and ArrowLeft move one step, Home and End jump to the ends; clicking a
//     segment moves the cursor there; the legend states the scale; a unique
//     longest step is labelled; a segment's tooltip carries its true cost.
//   - HeroCounter (16): one tile per declared counter, whose accessible name
//     carries the step's value and what the value means.
//   - LedgerFlow (10): on every step, the band widths leaving the left equal
//     the band widths arriving on the right, measured from the drawn SVG, and
//     no drawn band is under 2 px in the diagram's own units.
//   - TraceCharts (24): a field that is constant over the trace is text, not
//     a chart; a varying one is a chart; clicking a chart moves the cursor.
// A screenshot of the last step is left in e2e/artifacts/<Component>/viz.png.
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const base = process.env.BASE_URL;
const component = process.env.COMPONENT ?? "component";
const traceEndpoint = process.env.TRACE_ENDPOINT;
if (!base || !traceEndpoint) {
  console.error("BASE_URL and TRACE_ENDPOINT are required (use e2e/run_check.sh)");
  process.exit(2);
}

const response = await (await fetch(`${base}${traceEndpoint}`)).json();
const trace = response.trace;
const viz = response.viz ?? {};
const problems = [];
const note = (msg) => problems.push(msg);
const done = [];

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });
page.on("pageerror", (e) => note(`page error: ${e.message}`));
await page.goto(`${base}/#step=0`, { waitUntil: "load" });

const hasTimeline = await page.waitForSelector(".tw-tl", { timeout: 15000 }).then(() => true, () => false);
const handle = page.locator(".tw-tl-handle");
const now = async () => Number(await handle.getAttribute("aria-valuenow")) - 1;

if (hasTimeline) {
  const steps = await page.locator(".tw-tl-seg").evaluateAll((els) => els.map((e) => Number(e.dataset.step)));
  if (steps.length !== trace.length) note(`timeline: ${steps.length} segments for ${trace.length} trace steps`);
  if (steps.some((s, i) => s !== i)) note("timeline: segments are not in trace order");

  await handle.focus();
  const start = await now();
  await page.keyboard.press("ArrowRight");
  if ((await now()) !== start + 1) note(`timeline: ArrowRight moved from ${start} to ${await now()}`);
  await page.keyboard.press("ArrowLeft");
  if ((await now()) !== start) note("timeline: ArrowLeft did not move back one step");
  await page.keyboard.press("End");
  if ((await now()) !== trace.length - 1) note("timeline: End did not reach the last step");
  await page.keyboard.press("ArrowRight");
  if ((await now()) !== trace.length - 1) note("timeline: ArrowRight ran past the last step");
  await page.keyboard.press("Home");
  if ((await now()) !== 0) note("timeline: Home did not reach the first step");

  const target = Math.min(2, trace.length - 1);
  await page.locator(`.tw-tl-seg[data-step="${target}"]`).click();
  if ((await now()) !== target) note(`timeline: clicking segment ${target} left the cursor at ${await now()}`);

  const legend = await page.locator(".tw-tl-scale-note").innerText();
  if (!/square root/.test(legend) || !/%/.test(legend)) note("timeline: the legend does not state the scale and its minimum");

  const costField = viz.timeline?.costField ?? "cycleCost";
  const costs = trace.map((s) => s[costField] ?? 1);
  const max = Math.max(...costs);
  const unique = costs.filter((c) => c === max).length === 1;
  const longest = page.locator(".tw-tl-longest");
  if (unique) {
    const text = (await longest.count()) ? await longest.innerText() : "";
    const want = viz.timeline?.longestReason || trace[costs.indexOf(max)].label;
    if (!text.includes(want)) note(`timeline: the longest step is not labelled with "${want}"`);
    const title = await page.locator(`.tw-tl-seg[data-step="${costs.indexOf(max)}"]`).getAttribute("title");
    if (!title?.includes(max.toLocaleString("en-US"))) note("timeline: the longest segment's tooltip lacks its true cost");
  } else if (await longest.count()) note("timeline: a longest step is labelled, but no single step is the longest");
  done.push(`timeline ${steps.length} segments`);
}

// Hero counters, on a step in the middle of the trace.
const heroes = viz.heroCounters ?? [];
if (heroes.length) {
  const at = Math.floor(trace.length / 2);
  await page.goto(`${base}/#step=${at}`, { waitUntil: "load" });
  await page.reload({ waitUntil: "load" });
  await page.waitForSelector(".tw-hero-counter", { timeout: 15000 });
  const names = await page.locator(".tw-hero-counter").evaluateAll((els) =>
    els.map((e) => ({ name: e.getAttribute("aria-label") ?? "", state: e.dataset.state })));
  if (names.length !== heroes.length) note(`hero counters: ${names.length} drawn, ${heroes.length} declared`);
  heroes.forEach((hero, i) => {
    const got = names[i];
    if (!got) return;
    const value = trace[at][hero.field];
    const shown = value.toLocaleString("en-US", { maximumFractionDigits: 2 });
    if (!got.name.includes(`${hero.label}: ${shown}`)) note(`hero ${hero.field}: the name "${got.name}" lacks the value ${shown}`);
    if (!got.name.includes(hero.meaning)) note(`hero ${hero.field}: the name does not say what the value means`);
    const expected = value === hero.expected ? "expected" : "off";
    if (got.state !== expected) note(`hero ${hero.field}: drawn as ${got.state} with value ${value}, expected ${hero.expected}`);
  });
  done.push(`${heroes.length} hero counters`);
}

// Ledgers and charts need the timeline's keyboard to walk the trace.
const ledgers = viz.ledgers ?? [];
const charts = viz.charts ?? [];
if (ledgers.length && hasTimeline) {
  await handle.focus();
  await page.keyboard.press("Home");
  let drawn = 0;
  for (let step = 0; step < trace.length; step++) {
    const figures = await page.locator(".tw-ledgerflow").evaluateAll((els) =>
      els.map((fig) => ({
        balanced: fig.dataset.balanced,
        flows: [...fig.querySelectorAll(".tw-lf-flow")].map((flow) => {
          const bands = [...flow.querySelectorAll(".tw-lf-band")].map((b) => Number(b.dataset.width));
          const side = (s) => [...flow.querySelectorAll(`.tw-lf-node[data-side="${s}"] rect`)]
            .reduce((sum, r) => sum + Number(r.getAttribute("height")), 0);
          return { bands, left: side("source"), right: side("sink") };
        }),
      })));
    if (figures.length !== ledgers.length) note(`ledger: ${figures.length} drawn, ${ledgers.length} declared (step ${step})`);
    for (const fig of figures) {
      for (const flow of fig.flows) {
        if (flow.bands.length === 0) continue;
        drawn += 1;
        const sum = flow.bands.reduce((a, b) => a + b, 0);
        // A node bar is at least 1 unit tall so an empty one is still visible.
        if (Math.abs(flow.left - flow.right) > 0.01) note(`ledger step ${step}: left ${flow.left} px, right ${flow.right} px`);
        if (Math.abs(flow.left - sum) > 0.01) note(`ledger step ${step}: bands sum to ${sum} px, nodes to ${flow.left} px`);
        if (flow.bands.some((w) => w < 2 - 1e-6)) note(`ledger step ${step}: a band is drawn under 2 px`);
      }
    }
    await page.keyboard.press("ArrowRight");
  }
  if (drawn === 0) note("ledger: no step drew a band");
  done.push(`ledger balanced on ${drawn} drawn flows`);
}

if (charts.length) {
  const constant = (f) => trace.every((s) => s[f] === trace[0][f]);
  const lineFields = charts.filter((c) => c.kind !== "stack").flatMap((c) => c.fields);
  const drawnFields = await page.locator(".tw-ch-line").evaluateAll((els) => els.map((e) => e.dataset.field));
  for (const f of lineFields) {
    if (constant(f) && drawnFields.includes(f)) note(`charts: ${f} never changes but is drawn as a chart`);
    if (!constant(f) && !drawnFields.includes(f)) note(`charts: ${f} changes but has no chart`);
  }
  if (lineFields.some(constant) && !(await page.locator(".tw-ch-constants").count())) {
    note("charts: constant fields are not collapsed into a line of text");
  }
  const stacks = charts.filter((c) => c.kind === "stack").length;
  if ((await page.locator(".tw-ch-stack").count()) !== stacks) note("charts: a declared stack is missing");
  const plot = page.locator(".tw-ch-plot.clickable").first();
  if (hasTimeline && (await plot.count())) {
    const box = await plot.boundingBox();
    await plot.click({ position: { x: 2, y: box.height / 2 } });
    if ((await now()) !== 0) note(`charts: clicking the left edge of a chart put the cursor at ${await now()}`);
    await plot.click({ position: { x: box.width - 2, y: box.height / 2 } });
    if ((await now()) !== trace.length - 1) note(`charts: clicking the right edge of a chart put the cursor at ${await now()}`);
  }
  done.push(`${charts.length} chart declarations`);
}

if (done.length === 0) note("nothing to check: no timeline on the page and no viz declaration in the response");
if (process.env.ARTIFACTS) {
  // The page scrolls inside the app shell, so make the window tall enough to hold it.
  await page.setViewportSize({ width: 1440, height: 4200 });
  const target = page.locator(".tw-traceviz").first();
  if (await target.count()) await target.screenshot({ path: `${process.env.ARTIFACTS}/viz.png` }).catch(() => {});
  await page.screenshot({ path: `${process.env.ARTIFACTS}/viz-page.png`, fullPage: true }).catch(() => {});
}
await browser.close();

if (problems.length) {
  console.error(`[${component}] viz: FAIL (${done.join("; ")})`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`[${component}] viz: ok (${done.join("; ")})`);
