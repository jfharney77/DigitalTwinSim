// FlowLayer acceptance checks (future_enhancements/11), against one live
// component. Run through the wrapper, which starts and stops the servers:
//
//   e2e/run_check.sh flowpath DellIR7000 DellPowerSwitchSN6000 NvidiaKyber800VDC
//
// Nothing here is written per twin. The paths come from GET /api/anatomy
// (`flowPaths`) and the steps from the component's trace, so the check
// follows the data:
//   - at a step where a path's trace field is above zero, the path draws
//     exactly one marker element and it is running a CSS animation;
//   - more flow is never slower: across the steps of the trace, a larger
//     value of the field never gives a longer animation period;
//   - at a step where the field is zero, that path draws no marker and no
//     arrowhead (the test steps there and counts them);
//   - with prefers-reduced-motion set, nothing on the page animates, the
//     moving markers are not displayed, and arrowheads and a rate label are;
//   - the legend carries the sentence that says speed is not a velocity.
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const base = process.env.BASE_URL;
const component = process.env.COMPONENT ?? "component";
const traceEndpoint = process.env.TRACE_ENDPOINT;
if (!base || !traceEndpoint) {
  console.error("BASE_URL and TRACE_ENDPOINT are required (use e2e/run_check.sh)");
  process.exit(2);
}

const anatomy = await (await fetch(`${base}/api/anatomy`)).json();
const trace = (await (await fetch(`${base}${traceEndpoint}`)).json()).trace;
const paths = anatomy.flowPaths ?? [];
const problems = [];
const note = (msg) => problems.push(msg);
if (paths.length === 0) note("the anatomy carries no flowPaths");

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);

async function openAt(context, step) {
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${base}/#step=${step}`, { waitUntil: "load" });
  await page.waitForSelector("[data-flow-legend]", { timeout: 15000 });
  await page.waitForTimeout(250); // let any hover or page transition settle
  if (errors.length) note(`step ${step}: page error ${errors[0]}`);
  return page;
}

// What the map shows for each path on this page.
const census = (page) =>
  page.evaluate(() => {
    const out = {};
    for (const g of document.querySelectorAll("[data-flow-path]")) {
      const marker = g.querySelector("[data-flow-marker]");
      const style = marker ? getComputedStyle(marker) : null;
      out[g.getAttribute("data-flow-path")] = {
        markers: g.querySelectorAll("[data-flow-marker]").length,
        arrows: g.querySelectorAll("[data-flow-arrow]").length,
        markerShown: !!style && style.display !== "none",
        animations: marker ? marker.getAnimations().filter((a) => a.playState === "running").length : 0,
        seconds: style ? parseFloat(style.animationDuration) : null,
        staticShown: !!g.querySelector(".flowpath-static") &&
          getComputedStyle(g.querySelector(".flowpath-static")).display !== "none",
        rateLabels: g.querySelectorAll(".flowpath-rate").length,
      };
    }
    return {
      paths: out,
      running: document.getAnimations().filter((a) => a.playState === "running").length,
      legend: document.querySelector("[data-flow-legend]")?.textContent ?? "",
    };
  });

const stepsWith = (path, test) => trace.map((s, i) => [i, s[path.rateKey]]).filter(([, v]) => test(v));
let counted = { flowing: 0, zero: 0, reduced: 0 };

// 1. Normal motion.
const normal = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const bySteps = new Map();
const seeStep = async (context, cache, step) => {
  if (!cache.has(step)) {
    const page = await openAt(context, step);
    cache.set(step, await census(page));
    await page.close();
  }
  return cache.get(step);
};
for (const path of paths) {
  const flowing = stepsWith(path, (v) => v > 0);
  const zero = stepsWith(path, (v) => v === 0);
  if (flowing.length === 0) note(`${path.id}: no step of the trace has flow`);
  if (zero.length === 0) note(`${path.id}: no step of the trace is a no-flow step`);
  const timings = [];
  for (const [step, value] of flowing) {
    const seen = (await seeStep(normal, bySteps, step)).paths[path.id];
    counted.flowing += 1;
    if (!seen) { note(`${path.id}: not drawn at step ${step}`); continue; }
    if (seen.markers !== 1) note(`${path.id}: ${seen.markers} marker elements at flowing step ${step}, want 1`);
    if (seen.animations < 1) note(`${path.id}: marker is not animating at step ${step}`);
    if (seen.staticShown) note(`${path.id}: static arrowheads are shown without reduced motion`);
    timings.push([value, seen.seconds]);
  }
  timings.sort((a, b) => a[0] - b[0]);
  for (let i = 1; i < timings.length; i++) {
    if (timings[i][1] > timings[i - 1][1] + 1e-6) {
      note(`${path.id}: ${timings[i][0]} ${path.unit} moves slower (${timings[i][1]}s) than ${timings[i - 1][0]} (${timings[i - 1][1]}s)`);
    }
  }
  for (const [step] of zero.slice(0, 2)) {
    const seen = (await seeStep(normal, bySteps, step)).paths[path.id];
    counted.zero += 1;
    if (!seen) { note(`${path.id}: no track at no-flow step ${step}`); continue; }
    if (seen.markers !== 0) note(`${path.id}: ${seen.markers} markers at no-flow step ${step}, want 0`);
    if (seen.arrows !== 0) note(`${path.id}: ${seen.arrows} arrowheads at no-flow step ${step}, want 0`);
  }
}
const anyStep = [...bySteps.values()][0];
if (anyStep && !anyStep.legend.includes("faster means more, not a measured velocity")) {
  note("the legend does not say that faster means more, not a measured velocity");
}
await normal.close();

// 2. Reduced motion: at every step that has flow somewhere, nothing animates.
const reduced = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  reducedMotion: "reduce",
});
const reducedSteps = new Map();
const busySteps = [...new Set(paths.flatMap((p) => stepsWith(p, (v) => v > 0).map(([i]) => i)))];
let shot = false;
for (const step of busySteps) {
  const page = await openAt(reduced, step);
  const seen = await census(page);
  if (!shot && process.env.ARTIFACTS) {
    await page.screenshot({ path: `${process.env.ARTIFACTS}/flowpath-reduced-motion.png` });
    shot = true;
  }
  await page.close();
  reducedSteps.set(step, seen);
  counted.reduced += 1;
  if (seen.running !== 0) note(`reduced motion, step ${step}: ${seen.running} animations are running on the page`);
  for (const path of paths) {
    if (!(trace[step][path.rateKey] > 0)) continue;
    const p = seen.paths[path.id];
    if (!p) { note(`reduced motion: ${path.id} not drawn at step ${step}`); continue; }
    if (p.markerShown) note(`reduced motion: ${path.id} still displays moving markers at step ${step}`);
    if (!p.staticShown || p.arrows < 1) note(`reduced motion: ${path.id} shows no static arrowhead at step ${step}`);
  }
  const labels = Object.values(seen.paths).reduce((n, p) => n + (p.staticShown ? p.rateLabels : 0), 0);
  if (labels < 1) note(`reduced motion, step ${step}: no rate label is shown`);
}
await reduced.close();
await browser.close();

const summary = `${paths.length} paths, ${trace.length} steps; checked ${counted.flowing} flowing and ${counted.zero} no-flow path-steps, ${counted.reduced} steps under reduced motion`;
if (problems.length) {
  console.error(`[${component}] flowpath: FAIL (${summary})`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`[${component}] flowpath: ok (${summary})`);
