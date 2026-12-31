// The cross-reference map (future_enhancements/18): the page draws every
// component and reference in crossrefs.json, a component can be chosen with
// the keyboard and lists its references, a line shows the sentence that makes
// it, the relation and family chips filter, and the isolated list is printed.
//
//   python3 -m http.server 6171 --bind 127.0.0.1 &     # the repo root, or site/
//   SITE_URL=http://127.0.0.1:6171 node e2e/crossrefs.check.mjs
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6170";
let exe; try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const problems = [], errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

const data = await (await fetch(site + "/crossrefs.json")).json();
const res = await page.goto(site + "/crossrefs.html", { waitUntil: "load" });
if (!res || res.status() !== 200) { console.error(`crossrefs.html: HTTP ${res && res.status()}`); process.exit(1); }
await page.waitForSelector(".node");

const nodes = await page.locator(".node").count();
const edges = await page.locator(".edge").count();
if (nodes !== data.nodes.length) problems.push(`${nodes} blocks drawn, ${data.nodes.length} components in the data`);
if (edges !== data.edges.length) problems.push(`${edges} lines drawn, ${data.edges.length} references in the data`);

// Keyboard: focus a component that has references, press Enter, read the panel.
const from = data.edges[0].from;
const n = data.nodes.find((x) => x.id === from);
await page.locator(`.node[data-id="${from}"]`).focus();
await page.keyboard.press("Enter");
const heading = await page.locator("#side h2").innerText();
if (heading !== n.name) problems.push(`choosing ${from} by keyboard showed "${heading}"`);
const outgoing = data.edges.filter((e) => e.from === from).length;
const listed = await page.locator("#side ul").first().locator("li").count();
if (listed !== outgoing) problems.push(`${from}: ${listed} outgoing references listed, ${outgoing} in the data`);
if ((await page.locator(".edge.on").count()) === 0) problems.push("choosing a component lit none of its lines");

// A reference shows its sentence and its source file.
await page.locator("#side ul").first().locator("button").first().click();
const quote = await page.locator("#side blockquote").innerText();
const known = data.edges.some((e) => e.from === from && e.sentence === quote);
if (!known) problems.push(`the sentence shown is not one of ${from}'s: "${quote.slice(0, 80)}"`);
if (!(await page.locator("#side code").innerText()).length) problems.push("a reference shows no source file");

// Relation chip: only that relation's lines stay.
for (const rel of data.relations) {
  await page.locator(`#f-relation button[data-value="${rel}"]`).click();
  const shown = await page.locator(".edge:not([hidden])").count();
  if (shown !== data.counts[rel]) problems.push(`relation "${rel}": ${shown} lines shown, ${data.counts[rel]} expected`);
}
await page.locator('#f-relation button[data-value="all"]').click();
const fam = data.families[0];
await page.locator(`#f-family button[data-value="${fam}"]`).click();
const famOf = Object.fromEntries(data.nodes.map((x) => [x.id, x.family]));
const expectFam = data.edges.filter((e) => famOf[e.from] === fam || famOf[e.to] === fam).length;
const shownFam = await page.locator(".edge:not([hidden])").count();
if (shownFam !== expectFam) problems.push(`family "${fam}": ${shownFam} lines shown, ${expectFam} expected`);

const iso = await page.locator("#isolated").innerText();
const nameOf = new Map(data.nodes.map((x) => [x.id, x.name]));
for (const id of data.isolated) if (!iso.includes(nameOf.get(id))) problems.push(`isolated component ${id} is not listed`);
if (!data.isolated.length && !/No component is isolated/.test(iso)) problems.push("the isolated line is missing");

if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
if (errors.length) problems.push(`page errors: ${errors.join("; ")}`);
await browser.close();
console.log(`crossrefs: ${nodes} components, ${edges} references, ${data.isolated.length} isolated`);
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("crossrefs ok");
