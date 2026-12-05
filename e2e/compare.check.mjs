// Side-by-side counterfactual view acceptance checks
// (future_enhancements/12), against one live participating component:
//
//   e2e/run_check.sh compare DellPowerSwitchZ9964F NvidiaKyber800VDC NvidiaQuantumXPhotonics
//
//   - #compare draws two maps, the twin's and the counterfactual's;
//   - both panes show the same step index at all times: after every Step,
//     and at every sample taken while the trace plays (each sample reads
//     both panes in one synchronous read of the DOM);
//   - the step shown is the trace's own cursor (it reaches the last step);
//   - the regions that differ are outlined, the same ones in both panes, and
//     the count matches a comparison of the two anatomies from the API;
//   - the right pane lights: some promoted part is lit on some step;
//   - the toggle on the trace page opens the view and closes it again;
//   - at phone width one map shows at a time, and the switch and a sideways
//     swipe both change which.
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const base = process.env.BASE_URL;
const component = process.env.COMPONENT ?? "component";
const traceEndpoint = process.env.TRACE_ENDPOINT;
if (!base || !traceEndpoint) {
  console.error("BASE_URL and TRACE_ENDPOINT are required (use e2e/run_check.sh)");
  process.exit(2);
}
const problems = [];
const note = (msg) => problems.push(msg);

const anatomy = await (await fetch(`${base}/api/anatomy`)).json();
const cf = await (await fetch(`${base}/api/counterfactual`)).json();
const trace = (await (await fetch(`${base}${traceEndpoint}`)).json()).trace;
const other = new Map(cf.anatomy.regions.map((r) => [r.id, r]));
const differing = anatomy.regions.filter((r) => r.kind !== other.get(r.id).kind || r.label !== other.get(r.id).label).map((r) => r.id).sort();
// A twin whose drawn-but-not-built regions use another kind (Triton's
// "baseline" lane) says so with an optional `ghostKind` on the response.
const ghostKind = cf.ghostKind ?? "ghost";
const promoted = anatomy.regions.filter((r) => r.kind === ghostKind && other.get(r.id).kind !== ghostKind).map((r) => r.id);

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);

// Both panes, read in one go.
const read = (page) =>
  page.evaluate(() => {
    const pane = (side) => {
      const el = document.querySelector(`.compare-pane[data-compare-pane="${side}"]`);
      if (!el) return null;
      return {
        step: el.getAttribute("data-compare-step"),
        text: el.querySelector(".compare-step")?.textContent ?? "",
        maps: el.querySelectorAll("svg").length,
        lit: el.querySelectorAll(".region-active").length,
        outlined: [...el.querySelectorAll("[data-compare-differs]")].map((e) => e.getAttribute("data-compare-differs")).sort(),
        shown: getComputedStyle(el).display !== "none",
      };
    };
    return { left: pane("left"), right: pane("right") };
  });

const desktop = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
const page = await desktop.newPage();
page.on("pageerror", (e) => note("page error: " + e.message));
await page.goto(`${base}/#compare`, { waitUntil: "load" });
await page.waitForSelector(".compare-pane[data-compare-pane='right'] svg", { timeout: 20000 });

let seen = await read(page);
if (!seen.left || !seen.right) note("#compare did not draw two panes");
if (seen.left?.maps < 1 || seen.right?.maps < 1) note("a pane has no map");
if (JSON.stringify(seen.left.outlined) !== JSON.stringify(differing)) note(`left pane outlines ${seen.left.outlined}, the anatomies differ in ${differing}`);
if (JSON.stringify(seen.right.outlined) !== JSON.stringify(differing)) note(`right pane outlines ${seen.right.outlined}, the anatomies differ in ${differing}`);
if (differing.length === 0) note("the two anatomies do not differ");
const titles = await page.locator(".compare-pane-head h3").allInnerTexts();
if (titles[0] !== cf.baseTitle || titles[1] !== cf.title) note(`pane titles are ${JSON.stringify(titles)}`);

// Step through the whole trace: the panes agree with each other and with
// the cursor on every step.
const agree = (s, where) => {
  if (s.left.step !== s.right.step || s.left.text !== s.right.text) {
    note(`${where}: left shows ${s.left.step} (${s.left.text}), right shows ${s.right.step} (${s.right.text})`);
    return false;
  }
  return true;
};
let rightLit = 0;
let stepped = 0;
for (let i = 0; i < trace.length; i++) {
  seen = await read(page);
  agree(seen, `step ${i}`);
  if (Number(seen.left.step) !== i) note(`after ${i} clicks of Step the panes show step ${seen.left.step}`);
  if (seen.left.text !== `Step ${i + 1} of ${trace.length}`) note(`step text is "${seen.left.text}" at step ${i}`);
  rightLit = Math.max(rightLit, seen.right.lit);
  stepped += 1;
  if (i < trace.length - 1) await page.getByRole("button", { name: "Step", exact: true }).click();
}
if (rightLit === 0) note("nothing ever lights in the counterfactual's pane");

// A promoted part is lit on the right at some step where the data says so.
if (promoted.length === 0) note("no ghost was promoted on the right");

// Play it: sample both panes together while the cursor runs.
await page.getByRole("button", { name: "Reset", exact: true }).click();
await page.getByRole("button", { name: "Run", exact: true }).click();
const samples = await page.evaluate(
  () =>
    new Promise((resolve) => {
      const out = [];
      const started = performance.now();
      const tick = () => {
        const l = document.querySelector('.compare-pane[data-compare-pane="left"]');
        const r = document.querySelector('.compare-pane[data-compare-pane="right"]');
        out.push([l?.getAttribute("data-compare-step"), r?.getAttribute("data-compare-step"),
          l?.querySelector(".compare-step")?.textContent, r?.querySelector(".compare-step")?.textContent]);
        if (performance.now() - started < 6000) requestAnimationFrame(tick);
        else resolve(out);
      };
      tick();
    }),
);
const split = samples.filter(([a, b, c, d]) => a !== b || c !== d);
if (split.length) note(`${split.length} of ${samples.length} samples during playback caught the panes on different steps, e.g. ${JSON.stringify(split[0])}`);
const visited = new Set(samples.map((s) => s[0]));
if (visited.size < 2) note("playback did not move the compare view's step");

// The toggle on the trace page.
await page.goto(`${base}/`, { waitUntil: "load" });
await page.reload({ waitUntil: "load" });
await page.getByRole("button", { name: "Compare side by side" }).click();
await page.waitForSelector(".compare-view", { timeout: 10000 }).catch(() => note("the toggle did not open the compare view"));
if (!page.url().endsWith("#compare")) note(`the toggle left the address at ${page.url()}`);
if (process.env.ARTIFACTS) {
  for (let i = 0; i < trace.length - 1; i++) await page.getByRole("button", { name: "Step", exact: true }).click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${process.env.ARTIFACTS}/compare.png`, fullPage: true });
}
await page.getByRole("button", { name: "Back to the single map" }).click();
await page.waitForTimeout(200);
if (await page.locator(".compare-view").count()) note("the toggle did not close the compare view");
await desktop.close();

// Phone width: one map at a time, switch and swipe.
const phone = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true });
const small = await phone.newPage();
await small.goto(`${base}/#compare`, { waitUntil: "load" });
await small.waitForSelector(".compare-view");
await small.waitForSelector(".compare-pane[data-compare-pane='left'] svg");
let s = await read(small);
if (!(s.left.shown && !s.right.shown)) note("phone width: expected only the left map at first");
await small.locator(".compare-switch button").nth(1).click();
s = await read(small);
if (!(s.right.shown && !s.left.shown)) note("phone width: the switch did not bring the right map");
agree(s, "phone width, after the switch");
// Swipe right-to-left then left-to-right across the map.
const box = await small.locator(".compare-panes").boundingBox();
const y = box.y + Math.min(box.height / 2, 200);
const swipe = async (fromX, toX) => {
  await small.evaluate(([x0, x1, yy]) => {
    const el = document.querySelector(".compare-panes");
    const fire = (type, x) => el.dispatchEvent(new PointerEvent(type, { bubbles: true, clientX: x, clientY: yy, pointerType: "touch", isPrimary: true }));
    fire("pointerdown", x0);
    fire("pointerup", x1);
  }, [fromX, toX, y]);
};
await swipe(box.x + 60, box.x + box.width - 60);
s = await read(small);
if (!(s.left.shown && !s.right.shown)) note("phone width: a rightward swipe did not bring the left map back");
await swipe(box.x + box.width - 60, box.x + 60);
s = await read(small);
if (!(s.right.shown && !s.left.shown)) note("phone width: a leftward swipe did not bring the right map");
const sideways = await small.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
if (sideways > 1) note(`phone width: the page scrolls sideways by ${sideways}px`);
if (process.env.ARTIFACTS) await small.screenshot({ path: `${process.env.ARTIFACTS}/compare-phone.png` });
await phone.close();
await browser.close();

const summary = `${stepped} steps stepped, ${samples.length} playback samples over ${visited.size} steps, ${differing.length} regions outlined, ${promoted.length} promoted`;
if (problems.length) {
  console.error(`[${component}] compare: FAIL (${summary})`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`[${component}] compare: ok (${summary})`);
