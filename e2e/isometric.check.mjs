// Isometric view acceptance checks (future_enhancements/15), against one
// live pilot component:
//
//   e2e/run_check.sh isometric DellPowerEdgeR760 DellPowerEdgeXE9680 NvidiaVeraRubinNVL72
//
//   - the anatomy page opens top-down: no isometric drawing until asked;
//   - switching to Isometric draws every region and says the heights are
//     illustrative;
//   - hit targets match the visible faces: at sample points over the whole
//     drawing, the region the browser would hit is a region one of whose
//     drawn faces contains that point, and never a region painted earlier
//     than another whose face also contains it;
//   - a real click on a top face, a left face and a right face of three
//     different regions selects exactly that region;
//   - "Explode layers" is reachable with no tour: it lifts every region
//     above the lowest level and leaves the lowest level where it was, and
//     a click on a lifted region still selects it.
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const base = process.env.BASE_URL;
const component = process.env.COMPONENT ?? "component";
if (!base) {
  console.error("BASE_URL is required (use e2e/run_check.sh)");
  process.exit(2);
}
const problems = [];
const note = (msg) => problems.push(msg);

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);
const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
page.on("pageerror", (e) => note("page error: " + e.message));
await page.goto(`${base}/#anatomy`, { waitUntil: "load" });
await page.waitForSelector(".iso-switch");

if (await page.locator(".iso-view").count()) note("the isometric view is showing before it was asked for");
if ((await page.locator(".iso-switch button[aria-pressed='true']").innerText()) !== "Top-down") {
  note("Top-down is not the pressed view on a fresh page");
}
if (await page.locator(".an-card svg").count() < 1) note("no top-down map on the anatomy page");

await page.getByRole("button", { name: "Isometric" }).click();
await page.waitForSelector(".iso-view");
const anatomy = await (await fetch(`${base}/api/anatomy`)).json();
const drawn = await page.locator("[data-iso-region]").count();
if (drawn !== anatomy.regions.length) note(`${drawn} regions drawn, the anatomy has ${anatomy.regions.length}`);
if (!(await page.locator(".iso-note").innerText()).includes("illustrative")) {
  note("the isometric view does not say its heights are illustrative");
}
await page.locator(".iso-view").scrollIntoViewIfNeeded();
await page.waitForTimeout(700);

// Sample the drawing. For each point: which region does the browser hit, and
// which regions have a face containing the point (in paint order)?
const survey = () =>
  page.evaluate(() => {
    const svg = document.querySelector(".iso-view");
    const box = svg.getBoundingClientRect();
    const groups = [...svg.querySelectorAll("[data-iso-region]")];
    const facesAt = (x, y) => {
      const owners = [];
      groups.forEach((g, order) => {
        for (const face of g.querySelectorAll("[data-iso-face]")) {
          const m = face.getScreenCTM().inverse();
          const p = new DOMPoint(x, y).matrixTransform(m);
          if (face.isPointInFill(p) || face.isPointInStroke(p)) {
            owners.push({ id: g.dataset.isoRegion, order, face: face.dataset.isoFace });
            break;
          }
        }
      });
      return owners;
    };
    const out = { samples: 0, wrong: [], spots: {} };
    const step = 6;
    for (let y = box.top + 2; y < box.bottom - 2; y += step) {
      for (let x = box.left + 2; x < box.right - 2; x += step) {
        if (y < 0 || y >= window.innerHeight) continue;
        const el = document.elementFromPoint(x, y);
        const hit = el && el.closest("[data-iso-region]");
        const owners = facesAt(x, y);
        out.samples += 1;
        if (!hit) {
          // Just inside a polygon's edge a stroke or a neighbour can win.
          continue;
        }
        const id = hit.dataset.isoRegion;
        const mine = owners.find((o) => o.id === id);
        const topmost = owners.length ? owners.reduce((a, b) => (b.order > a.order ? b : a)) : null;
        if (!mine && owners.length) out.wrong.push(`(${x | 0},${y | 0}) hits ${id}, but only ${owners.map((o) => o.id)} are drawn there`);
        else if (mine && topmost && topmost.id !== id) out.wrong.push(`(${x | 0},${y | 0}) hits ${id} under ${topmost.id}`);
        if (mine && topmost && topmost.id === id) {
          // A point well inside this face: its neighbours hit the same face.
          const key = `${id}|${mine.face}`;
          const inside = [[4, 0], [-4, 0], [0, 4], [0, -4]].every(([dx, dy]) => {
            const e2 = document.elementFromPoint(x + dx, y + dy);
            const o2 = facesAt(x + dx, y + dy);
            const t2 = o2.length ? o2.reduce((a, b) => (b.order > a.order ? b : a)) : null;
            return e2 && e2.closest("[data-iso-region]") === hit && t2 && t2.id === id && t2.face === mine.face;
          });
          if (inside && !out.spots[key]) out.spots[key] = { id, face: mine.face, x, y, level: Number(hit.dataset.isoLevel) };
        }
      }
    }
    return out;
  });

async function clickAndExpect(spot, why) {
  // A click on the selected region unselects it, so start from unselected.
  const already = await page.locator(`[data-iso-region="${spot.id}"][aria-pressed='true']`).count();
  if (already) await page.mouse.click(spot.x, spot.y);
  await page.mouse.click(spot.x, spot.y);
  const pressed = await page.locator("[data-iso-region][aria-pressed='true']").evaluateAll((els) => els.map((e) => e.dataset.isoRegion));
  if (pressed.length !== 1 || pressed[0] !== spot.id) {
    note(`${why}: clicked the ${spot.face} face of ${spot.id} at (${spot.x | 0},${spot.y | 0}); selected ${JSON.stringify(pressed)}`);
    return false;
  }
  const label = anatomy.regions.find((r) => r.id === spot.id).label;
  const heading = await page.locator("aside.controls .an-panel h2").first().innerText();
  if (label && heading !== label) note(`${why}: the panel shows "${heading}", not "${label}"`);
  return true;
}

const flat = await survey();
if (flat.wrong.length) note(`${flat.wrong.length} of ${flat.samples} sample points hit a region that is not the one drawn there, e.g. ${flat.wrong[0]}`);
const clicked = [];
for (const face of ["top", "left", "right"]) {
  const spot = Object.values(flat.spots).find((s) => s.face === face && !clicked.some((c) => c.id === s.id));
  if (!spot) { note(`no clickable ${face} face found`); continue; }
  if (await clickAndExpect(spot, "collapsed")) clicked.push(spot);
}
if (process.env.ARTIFACTS) await page.locator(".iso-view").screenshot({ path: `${process.env.ARTIFACTS}/isometric.png` });

// Explode, with no tour involved.
const tops = () => page.locator("[data-iso-region]").evaluateAll((els) =>
  // Measured from the drawing's own top edge, so page scroll does not count.
  Object.fromEntries(els.map((e) => [e.dataset.isoRegion, {
    level: Number(e.dataset.isoLevel),
    top: e.getBoundingClientRect().top - e.ownerSVGElement.getBoundingClientRect().top,
  }])));
const before = await tops();
await page.getByRole("button", { name: "Explode layers" }).click();
await page.waitForTimeout(900);
if ((await page.locator(".iso-view").getAttribute("data-iso-exploded")) !== "true") note("Explode layers did not explode the view");
const after = await tops();
let lifted = 0;
for (const [id, b] of Object.entries(before)) {
  const moved = b.top - after[id].top;
  if (b.level === 0 && Math.abs(moved) > 0.5) note(`${id} is on the lowest level and moved ${moved.toFixed(1)}px`);
  if (b.level > 0) {
    lifted += 1;
    if (moved < 5) note(`${id} is on level ${b.level} and did not lift (${moved.toFixed(1)}px)`);
  }
}
if (lifted === 0) note("no region sits above the lowest level, so exploding moves nothing");
const blown = await survey();
if (blown.wrong.length) note(`exploded: ${blown.wrong.length} of ${blown.samples} sample points hit the wrong region, e.g. ${blown.wrong[0]}`);
const high = Object.values(blown.spots).find((s) => s.level > 0);
let explodedClick = false;
if (!high) note("exploded: no clickable face on a lifted region");
else explodedClick = await clickAndExpect(high, "exploded");
if (process.env.ARTIFACTS) await page.locator(".iso-view").screenshot({ path: `${process.env.ARTIFACTS}/isometric-exploded.png` });

// Back to top-down: the map the page opened with returns.
await page.getByRole("button", { name: "Top-down" }).click();
await page.waitForTimeout(200);
if (await page.locator(".iso-view").count()) note("Top-down did not bring the flat map back");

// The tour uses the same view once the reader has chosen it: the stage is
// the isometric drawing, and a layer the tour peels is lifted, not just faded.
await page.getByRole("button", { name: "Isometric" }).click();
await page.goto(`${base}/#tour`, { waitUntil: "load" });
await page.waitForSelector(".tour-caption", { timeout: 20000 });
let tourIso = (await page.locator(".iso-view").count()) > 0;
if (!tourIso) note("the tour did not draw the isometric view the reader chose");
let peeledSteps = 0;
const tourSteps = (await (await fetch(`${base}/api/tour`)).json()).tour.steps.length;
for (let i = 0; i < tourSteps && tourIso; i++) {
  const peeled = await page.locator("[data-iso-region]").evaluateAll((els) =>
    els.filter((e) => Number(getComputedStyle(e).opacity) < 1 && !/translate\(0px, 0px\)|translate\(0px, -0px\)/.test(e.style.transform)).length);
  if (peeled > 0) {
    if (peeledSteps === 0 && process.env.ARTIFACTS) {
      await page.waitForTimeout(700);
      await page.locator(".iso-view").screenshot({ path: `${process.env.ARTIFACTS}/isometric-tour-peel.png` });
    }
    peeledSteps += 1;
  }
  if (i < tourSteps - 1) await page.getByRole("button", { name: "Next", exact: true }).click();
  await page.waitForTimeout(150);
}
if (tourIso && peeledSteps === 0) note("no tour step lifted a peeled layer in the isometric view");

await browser.close();
const summary = `${peeledSteps} of ${tourSteps} tour steps lift a peeled layer; ${drawn} regions; ${flat.samples} + ${blown.samples} hit samples; clicked ${clicked.map((c) => `${c.id} (${c.face})`).join(", ")}${explodedClick ? `, and ${high.id} while exploded` : ""}; ${lifted} regions lift`;
if (problems.length) {
  console.error(`[${component}] isometric: FAIL (${summary})`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`[${component}] isometric: ok (${summary})`);
