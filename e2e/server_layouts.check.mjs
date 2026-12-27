// The PowerEdge R740 to R770 layout page (DCI-406): four plans at one scale,
// every part pickable by mouse and keyboard, every size in mm, inches and its
// basis, the configurations and the tolerance stated, and no sideways scroll.
// Everything is compared with server_layouts.json.
//
//   python3 -m http.server 6171 --bind 127.0.0.1 &     # the repo root, or site/
//   SITE_URL=http://127.0.0.1:6171 node e2e/server_layouts.check.mjs
//   SHOT=e2e/artifacts/server-layouts  ...             # also save screenshots, both themes
import { chromium } from "@playwright/test";
import { existsSync, mkdirSync } from "node:fs";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6170";
let exe; try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {});
const J = await (await fetch(site + "/server_layouts.json")).json();
const D = J.servers;
const problems = [];
const inch = (m) => (m / 25.4).toFixed(1);
const n1 = (v) => (Number.isInteger(v) ? "" + v : v.toFixed(1));
const KINDS = ["psus", "memory", "cpus", "fans", "drives", "risers", "board", "network", "mgmt", "boot", "raid", "backplane"];

async function open(width, theme) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 1, colorScheme: theme ?? "light" });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const res = await page.goto(site + "/server-layouts.html", { waitUntil: "load" });
  if (!res || res.status() !== 200) { problems.push(`server-layouts.html: HTTP ${res && res.status()}`); }
  await page.waitForSelector("body[data-ready]");
  return { ctx, page, errors };
}

// --- at each width: no errors, no sideways scroll, four equal plans.
for (const width of [360, 390, 1280]) {
  const { ctx, page, errors } = await open(width);
  const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  if (over > 0) problems.push(`${width} px: the page scrolls sideways by ${over} px`);
  const plans = await page.locator("#four svg").evaluateAll((s) => s.map((x) => [x.getAttribute("viewBox"), Math.round(x.getBoundingClientRect().width * 10) / 10]));
  if (plans.length !== D.length) problems.push(`${width} px: ${plans.length} plans drawn, ${D.length} servers in the data`);
  if (new Set(plans.map((p) => p[0])).size !== 1) problems.push(`${width} px: the plans do not share one viewBox: ${plans.map((p) => p[0])}`);
  if (new Set(plans.map((p) => p[1])).size !== 1) problems.push(`${width} px: the plans are not one width: ${plans.map((p) => p[1])}`);
  if (errors.length) problems.push(`${width} px: page errors: ${errors.join("; ")}`);
  await ctx.close();
}

const { ctx, page, errors } = await open(1280);

// --- every part, by mouse for even ones and keyboard for odd ones.
for (const [i, k] of KINDS.entries()) {
  const btn = page.locator(`#chips button[data-k="${k}"]`);
  if (i % 2) { await btn.focus(); await page.keyboard.press(i % 4 === 1 ? "Enter" : "Space"); } else await btn.click();
  if ((await btn.getAttribute("aria-pressed")) !== "true") problems.push(`${k}: its button is not pressed after choosing it`);
  for (const s of D) {
    const want = s.parts.filter((p) => p.kind === k);
    const fig = page.locator(`#four figure[data-server="${s.name}"]`);
    const lit = await fig.locator(`svg .on[data-kind="${k}"]`).count();
    if (lit !== want.length) problems.push(`${s.name} ${k}: ${lit} shapes filled, ${want.length} parts in the data`);
    const capText = await fig.locator("figcaption").innerText();
    if (!want.length) {
      if (!/Not shown|On the system board/.test(capText)) problems.push(`${s.name} ${k}: nothing drawn and the caption does not say so`);
      continue;
    }
    const p = want[0];
    if (!capText.includes(`${n1(p.w)} × ${n1(p.l)} mm`)) problems.push(`${s.name} ${k}: caption lacks ${n1(p.w)} × ${n1(p.l)} mm`);
    if (!capText.includes(`${inch(p.w)} × ${inch(p.l)} in`)) problems.push(`${s.name} ${k}: caption lacks the inches`);
    for (const b of new Set([p.bw, p.bl])) if (!capText.includes(b)) problems.push(`${s.name} ${k}: caption lacks the basis word "${b}"`);
  }
}

// --- the size table agrees with the data, cell by cell.
for (const [k, i, label] of J.table) {
  for (const s of D) {
    const td = page.locator(`#all tr[data-row="${k}:${i}"] td[data-l="${s.name}"]`);
    const text = await td.innerText();
    const p = k === "pkg" ? { w: s.pkg[0], l: s.pkg[1], bw: "standard", bl: "standard", pkg: true } : s.parts.filter((q) => q.kind === k)[i];
    if (!p) continue;
    const l = p.pkg ? p.l.toFixed(1) : n1(p.l);
    if (!text.includes(`${n1(p.w)} × ${l}`)) problems.push(`table ${label} ${s.name}: "${text}" lacks ${n1(p.w)} × ${l}`);
    if (!text.includes(`${inch(p.w)} × ${inch(p.l)} in`)) problems.push(`table ${label} ${s.name}: lacks the inches`);
    for (const b of new Set([p.bw, p.bl])) if (!text.includes(b)) problems.push(`table ${label} ${s.name}: lacks the basis word "${b}"`);
  }
}
const cnt = await page.locator("#cnt").innerText();
const C = J.counts, tot = C.published + C.standard + C.measured + C.estimate;
for (const v of [tot, C.published, C.standard, C.measured, C.estimate, J.chassis_values])
  if (!cnt.includes(String(v))) problems.push(`the basis count line lacks ${v}: "${cnt}"`);

// --- gaps, configurations, tolerance, the statement that Dell does not publish.
for (const s of D) for (const [k, v] of Object.entries(s.gaps)) {
  const t = await page.locator(`#gaps [data-gap="${k}"]`).innerText();
  if (!t.includes(`${n1(v)} mm`)) problems.push(`gap ${k} ${s.name}: ${n1(v)} mm not shown`);
}
for (const s of D) {
  const t = await page.locator(`#fit li[data-server="${s.name}"]`).innerText();
  if (!t.includes(s.fit)) problems.push(`${s.name}: its configuration is not stated`);
}
const body = await page.locator("main").innerText();
for (const must of ["The four drawings show different configurations", "Dell does not publish the size or position",
                    `Trust a measured size to about ${J.notes.tolerance_mm} mm`])
  if (!body.includes(must)) problems.push(`the page does not say "${must}"`);
const srcs = await page.locator("#src li").count();
if (srcs !== J.sources.length) problems.push(`${srcs} sources listed, ${J.sources.length} in the data`);

// --- the server buttons and the overlay redraw without errors.
for (const s of D) {
  await page.locator("#one button", { hasText: s.name }).click();
  if (!(await page.locator("#bigh").innerText()).startsWith(s.name)) problems.push(`choosing ${s.name} did not open it`);
}
await page.selectOption("#a", D[1].name); await page.selectOption("#b", D[2].name);
if (!(await page.locator("#ovh").innerText()).includes(D[1].name)) problems.push("the overlay did not follow the select");

if (process.env.SHOT) {
  mkdirSync(process.env.SHOT, { recursive: true });
  await page.locator('#chips button[data-k="psus"]').click();
  await page.locator("#one button", { hasText: "R770" }).click();
  await page.screenshot({ path: `${process.env.SHOT}/light-1280.png`, fullPage: true });
  for (const [w, theme] of [[1280, "dark"], [390, "light"], [390, "dark"]]) {
    const o = await open(w, theme);
    await o.page.screenshot({ path: `${process.env.SHOT}/${theme}-${w}.png`, fullPage: true });
    await o.ctx.close();
  }
}
if (errors.length) problems.push(`page errors: ${errors.join("; ")}`);
await ctx.close();
await browser.close();
console.log(`server-layouts: ${D.length} servers, ${KINDS.length} parts picked, ${J.table.length} table rows`);
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("server layouts ok");
