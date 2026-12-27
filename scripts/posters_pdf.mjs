// Print each poster page to PDF and check it (future_enhancements/19).
//
//   node scripts/posters_pdf.mjs <posters-dir> [Name ...]
//
// For every <Name>.html in the directory (or just the ones named) this:
//
//   1. opens the page with print media emulated and measures every piece of
//      text on it, HTML and SVG, in printed points. A CSS pixel prints at
//      1/96 inch, so pt = px * 0.75; SVG text is scaled by its own transform.
//      Anything under the page's stated floor (data-min-pt, 9) is a problem.
//   2. checks nothing spills out of the poster box, which clips: a clipped
//      line would otherwise vanish without the page count noticing.
//   3. writes <Name>.pdf with page.pdf() at the page's own @page size and
//      counts the pages in the file. Anything but one is a problem.
//
// It prints one JSON array on stdout, one entry per poster:
//   { name, pages, minPt, smallest, problems: [...] }
// and exits 1 if any poster has a problem. scripts/gen_posters.py runs it.
import { chromium } from "@playwright/test";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const dir = resolve(process.argv[2] ?? "site/posters");
const named = process.argv.slice(3);
const names = named.length
  ? named
  : readdirSync(dir).filter((f) => f.endsWith(".html") && f !== "index.html").map((f) => f.replace(/\.html$/, "")).sort();

// The same fallback as e2e/playwright.config.ts: the bundled Chromium if it is
// there, else the system Chrome.
function launchOptions() {
  if (process.env.SMOKE_CHROME) return { executablePath: process.env.SMOKE_CHROME };
  let bundled = "";
  try { bundled = chromium.executablePath(); } catch { bundled = ""; }
  if (bundled && existsSync(bundled)) return {};
  if (existsSync("/usr/bin/google-chrome")) return { executablePath: "/usr/bin/google-chrome" };
  return {};
}

// Page objects in the file. Chromium writes them uncompressed, one
// `/Type /Page` dictionary each (`/Type /Pages` is the tree node, not a page).
const countPages = (buf) => (buf.toString("latin1").match(/\/Type\s*\/Page(?![a-zA-Z])/g) ?? []).length;

const browser = await chromium.launch(launchOptions());
const context = await browser.newContext();
const report = [];
for (const name of names) {
  const problems = [];
  const file = join(dir, `${name}.html`);
  if (!existsSync(file)) {
    report.push({ name, pages: 0, minPt: 0, smallest: "", problems: ["no page to print"] });
    continue;
  }
  const page = await context.newPage();
  await page.goto(pathToFileURL(file).href, { waitUntil: "load" });
  await page.emulateMedia({ media: "print" });
  const measured = await page.evaluate(() => {
    const poster = document.querySelector(".poster");
    const floor = Number(poster?.getAttribute("data-min-pt") ?? 9);
    let min = Infinity, smallest = "";
    const under = [];
    const note = (pt, text) => {
      if (pt < min) { min = pt; smallest = text; }
      if (pt < floor - 0.01) under.push(`${pt.toFixed(1)} pt: "${text.slice(0, 40)}"`);
    };
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const text = node.textContent.trim();
      const el = node.parentElement;
      if (!text || !el || el.closest("style, script, title")) continue;
      let px = parseFloat(getComputedStyle(el).fontSize);
      const svg = el.closest("svg");
      if (svg && el instanceof SVGGraphicsElement) {
        // User units to CSS pixels: the element's own transform to the screen.
        const m = el.getScreenCTM();
        px *= Math.sqrt(Math.abs(m.a * m.d - m.b * m.c));
      }
      note(px * 0.75, text);
    }
    // Spill: the poster clips, so compare what it holds with what it shows.
    // The two columns are checked on their own as well: a column that outgrew
    // its row would run under the footer without making the poster any taller.
    const spill = [];
    for (const col of document.querySelectorAll(".poster > .mapbox, .poster > aside")) {
      const box = col.getBoundingClientRect();
      const last = col.lastElementChild?.getBoundingClientRect();
      if (last && (last.bottom > box.bottom + 1 || col.scrollWidth > col.clientWidth + 1)) {
        spill.push(`the ${col.tagName === "ASIDE" ? "right" : "map"} column is too long for the page`);
      }
    }
    if (poster) {
      const box = poster.getBoundingClientRect();
      if (poster.scrollHeight > poster.clientHeight + 1 || poster.scrollWidth > poster.clientWidth + 1) {
        for (const el of poster.querySelectorAll("header, section, aside, footer, li, p, h2")) {
          const r = el.getBoundingClientRect();
          if (r.bottom > box.bottom + 1 || r.right > box.right + 1) {
            spill.push(`${el.tagName.toLowerCase()} "${(el.textContent ?? "").trim().slice(0, 30)}"`);
            if (spill.length >= 3) break;
          }
        }
        if (!spill.length) spill.push("content is taller or wider than the poster box");
      }
    }
    return { floor, min: Number.isFinite(min) ? min : 0, smallest, under, spill, hasPoster: !!poster };
  });
  if (!measured.hasPoster) problems.push("no .poster element");
  if (measured.under.length) problems.push(`text under ${measured.floor} pt — ${measured.under.slice(0, 3).join(", ")}`);
  if (measured.spill.length) problems.push(`content spills out of the page — ${measured.spill.join(", ")}`);
  const pdf = join(dir, `${name}.pdf`);
  await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true });
  const pages = countPages(readFileSync(pdf));
  if (pages !== 1) problems.push(`${pages} pages, not 1`);
  report.push({ name, pages, minPt: Math.round(measured.min * 10) / 10, smallest: measured.smallest.slice(0, 60), problems });
  await page.close();
}
await browser.close();
process.stdout.write(JSON.stringify(report, null, 1) + "\n");
process.exit(report.some((r) => r.problems.length) ? 1 : 0);
