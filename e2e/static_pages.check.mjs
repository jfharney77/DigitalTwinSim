// Hosted-site check for the pages that are not twins: root index, Learn,
// CustomerSetup. Run by scripts/smoke_static.sh against a plain static server.
// Asserts that no link still points at localhost, that hosted twins' links land
// on a sibling path that answers 200, that liveness chips read "hosted", and
// that no page asks any other host for an image (nothing is hotlinked). Every
// customer-setup page and the picture gallery on the root index are covered.
import { chromium } from "@playwright/test";
import { existsSync, readdirSync } from "node:fs";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6170";
const hosted = await (await fetch(site + "/hosted.json")).json();
const setups = readdirSync(new URL("../CustomerSetup/", import.meta.url), { withFileTypes: true })
  .filter((d) => d.isDirectory() && existsSync(new URL(`../CustomerSetup/${d.name}/setup.html`, import.meta.url)))
  .map((d) => `/CustomerSetup/${d.name}/setup.html`).sort();
const pages = ["/", "/crossrefs.html", "/server-layouts.html", "/Learn/", "/CustomerSetup/", ...setups];
const siteHost = new URL(site).host;

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);
const problems = [];
for (const p of pages) {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const foreignImages = [];
  page.on("request", (r) => {
    if (r.resourceType() === "image" && /^https?:/i.test(r.url()) && new URL(r.url()).host !== siteHost) foreignImages.push(r.url());
  });
  const res = await page.goto(site + p, { waitUntil: "load" });
  if (!res || res.status() !== 200) { problems.push(`${p}: HTTP ${res && res.status()}`); continue; }
  await page.waitForTimeout(2500); // chips ping with a 2 s timeout
  // Lazy images load only when scrolled to; walk the page so every one is asked for.
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 40)); }
    window.scrollTo(0, 0);
  });
  await page.waitForLoadState("networkidle").catch(() => {});
  if (foreignImages.length) problems.push(`${p}: ${foreignImages.length} image(s) requested from another host: ${[...new Set(foreignImages)].slice(0, 3).join(", ")}`);
  const broken = await page.locator("img").evaluateAll((imgs) => imgs.filter((i) => i.complete && i.naturalWidth === 0).map((i) => i.getAttribute("src")));
  if (broken.length) problems.push(`${p}: image(s) did not load: ${broken.slice(0, 5).join(", ")}`);
  const local = await page.locator('a[href^="http://localhost"], a[href^="http://127.0.0.1"]').count();
  if (local) problems.push(`${p}: ${local} link(s) still point at localhost`);
  const hrefs = await page.locator("a[href]").evaluateAll((as) => as.map((a) => a.href));
  const twinLinks = [...new Set(hrefs.map((h) => h.split("#")[0]))].filter((h) =>
    hosted.built.some((d) => h.endsWith("/" + d + "/")));
  for (const h of twinLinks) {
    const r = await fetch(h);
    if (r.status !== 200) problems.push(`${p}: ${h} -> ${r.status}`);
  }
  const chips = await page.locator(".chip").allInnerTexts();
  if (chips.some((c) => /^(running|not running|checking)/.test(c))) problems.push(`${p}: chip still says ${JSON.stringify(chips)}`);
  if (errors.length) problems.push(`${p}: ${errors.join("; ")}`);
  console.log(`${p}: ${twinLinks.length} hosted twin link(s), chips: ${[...new Set(chips)].join(" | ") || "none"}`);
  await page.close();
}
await browser.close();
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("static pages ok");
