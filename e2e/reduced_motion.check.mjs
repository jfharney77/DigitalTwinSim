// Reduced-motion check (DCI-115), against one live component. Run through the
// wrapper, which starts and stops the servers:
//
//   e2e/run_check.sh reduced_motion GPU DellPowerStore NvidiaIGX PhysicsCDU
//
// Nothing here is written per twin. The routes come from the component's
// frontend/smoke.json, and whether it should pulse at all is read from its
// source (a view that sets the `region-active` class).
//
//   - Reduced motion (`prefers-reduced-motion: reduce` emulated): on every
//     route, after one trace step and a 2 s wait, no animation with an
//     infinite iteration count is running. On the trace page the lit region
//     must still read as lit without the pulse: its outline is heavier than
//     under normal motion, and heavier than, and a different colour from, an
//     unlit region's. Every fan or pump dash line (`.flow-slow`, `.flow-mid`,
//     `.flow-fast`) ends in the shared arrowhead marker instead of moving.
//     (A trace page that lights its own blocks with the
//     shared keyframes and no `.region-active` is held to the first rule and
//     the normal-motion one only, and the summary says so.)
//   - Normal motion: on the trace page a lit region's rect is running an
//     infinite animation, so the check cannot pass by deleting the highlight.
//     A component whose source never sets `region-active` (the physics apps)
//     has no pulse to find; what it does animate is listed instead.
//
// ARTIFACTS (set by the wrapper) receives reduced-motion.png and
// normal-motion.png of the trace page. ROUTE_LIMIT caps the routes visited
// under reduced motion (default 12).
import { chromium } from "@playwright/test";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const base = process.env.BASE_URL;
const component = process.env.COMPONENT ?? "component";
if (!base) {
  console.error("BASE_URL is required (use e2e/run_check.sh)");
  process.exit(2);
}
const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const entry = JSON.parse(readFileSync(join(repo, "components.json"), "utf8")).components.find(
  (c) => c.name === component,
);
const frontend = join(repo, entry?.directory ?? component, "frontend");

// Does any view of this component mark a region as active?
function sourceMentions(dir, needle) {
  if (!existsSync(dir)) return false;
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) {
      if (sourceMentions(p, needle)) return true;
    } else if (/\.tsx?$/.test(name) && readFileSync(p, "utf8").includes(needle)) {
      return true;
    }
  }
  return false;
}
const expectsPulse = sourceMentions(join(frontend, "src"), "region-active");

let hashes = [""];
const manifest = join(frontend, "smoke.json");
if (existsSync(manifest)) {
  const routes = JSON.parse(readFileSync(manifest, "utf8")).routes ?? [];
  hashes = [...new Set(["", ...routes.map((r) => r.hash ?? "")])];
}
hashes = hashes.slice(0, Number(process.env.ROUTE_LIMIT ?? 12));

const problems = [];
const note = (msg) => problems.push(msg);

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);

// Open a route and step the trace until a region is lit (at least one step
// where the page has a Step button), then let 2 s pass.
async function open(context, hash) {
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${base}/${hash}`, { waitUntil: "load" });
  await page.waitForSelector("svg, .app", { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(400);
  const step = page.locator("button:text-is('Step')").first();
  let steps = 0;
  for (let i = 0; i < 12; i++) {
    if (!(await step.isVisible().catch(() => false)) || !(await step.isEnabled().catch(() => false))) break;
    if (i > 0 && (await page.locator(".region-active").count()) > 0) break;
    await step.click();
    steps += 1;
    await page.waitForTimeout(150);
  }
  await page.waitForTimeout(2000);
  if (errors.length) note(`${hash || "/"}: page error ${errors[0]}`);
  return { page, steps };
}

// What moves on the page, and how the lit and unlit regions are outlined.
const census = (page) =>
  page.evaluate(() => {
    const endless = document.getAnimations().filter((a) => {
      const t = a.effect?.getTiming();
      return t && t.iterations === Infinity && a.playState === "running";
    });
    const describe = (a) => {
      const el = a.effect?.target;
      const cls = el?.getAttribute?.("class") ?? "";
      return `${a.animationName ?? a.id ?? "animation"} on <${el?.tagName?.toLowerCase() ?? "?"}${cls ? ` class="${cls}"` : ""}>`;
    };
    const outline = (g) => {
      const rect = g?.querySelector("rect");
      if (!rect) return null;
      const s = getComputedStyle(rect);
      return { width: parseFloat(s.strokeWidth), colour: s.stroke, attr: parseFloat(rect.getAttribute("stroke-width") ?? "NaN") };
    };
    const allLit = [...document.querySelectorAll(".region-active")];
    // A ghost (an absent part, drawn with a fixed dotted 1.5px outline by
    // a11y.css) says "lit" with its fill and colour, not its weight, so the
    // outline is compared on an ordinary lit region when there is one.
    const plainLit = allLit.filter((g) => !g.hasAttribute("data-ghost"));
    const lit = plainLit.length ? plainLit : allLit;
    // An ordinary unlit region: not a failed one, and not a ghost (a part
    // that is absent on purpose, which a11y.css draws dotted and heavier).
    const unlit = [...document.querySelectorAll(".an-region:not(.region-active):not(.region-failed):not([data-ghost])")];
    // Fan and pump dash lines (motion.css's .flow-*): under reduced motion
    // each must end in the shared still arrowhead, and the marker must exist.
    const flows = [...document.querySelectorAll(":is(.flow-slow, .flow-mid, .flow-fast) :is(line, path)")];
    const arrowed = flows.filter((el) => /#twin-flow-arrow/.test(getComputedStyle(el).markerEnd ?? ""));
    return {
      flowLines: flows.length,
      flowArrowed: arrowed.length,
      flowMarker: !!document.querySelector("marker#twin-flow-arrow"),
      endless: endless.map(describe),
      litCount: lit.length,
      litGhostOnly: plainLit.length === 0 && allLit.length > 0,
      // The shared pulse by name too: a twin may drive its own lit blocks
      // with it under another class (DellAlienware's power path).
      pulsing: endless.filter((a) => a.effect?.target?.closest?.(".region-active") || a.animationName === "region-pulse").length,
      lit: outline(lit[0]),
      unlit: outline(unlit[0]),
    };
  });

// 1. Normal motion, trace page: the pulse runs.
const normal = await browser.newContext({ viewport: { width: 1440, height: 900 } });
let normalSeen;
{
  const { page } = await open(normal, "");
  normalSeen = await census(page);
  if (process.env.ARTIFACTS) await page.screenshot({ path: `${process.env.ARTIFACTS}/normal-motion.png` });
  await page.close();
  if (expectsPulse) {
    if (normalSeen.pulsing === 0) {
      note(normalSeen.litCount === 0
        ? "normal motion: no region is lit and nothing pulses on the trace page after stepping"
        : "normal motion: a region is lit and nothing in it is pulsing");
    }
  }
}
await normal.close();

// 2. Reduced motion, every route: nothing repeats for ever.
const reduced = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  reducedMotion: "reduce",
});
let reducedSeen;
for (const hash of hashes) {
  const { page } = await open(reduced, hash);
  const seen = await census(page);
  if (hash === "") {
    reducedSeen = seen;
    if (process.env.ARTIFACTS) await page.screenshot({ path: `${process.env.ARTIFACTS}/reduced-motion.png` });
  }
  await page.close();
  if (seen.flowLines && (seen.flowArrowed < seen.flowLines || !seen.flowMarker)) {
    note(`reduced motion, ${hash || "/"}: ${seen.flowArrowed} of ${seen.flowLines} flow line(s) end in an arrowhead` +
      (seen.flowMarker ? "" : " and the page has no #twin-flow-arrow marker"));
  }
  if (seen.endless.length) {
    note(`reduced motion, ${hash || "/"}: ${seen.endless.length} endless animation(s) running: ${[...new Set(seen.endless)].slice(0, 3).join("; ")}`);
  }
}
await reduced.close();
await browser.close();

// 3. The lit region still reads as lit when it is still.
if (expectsPulse && reducedSeen) {
  const { lit, unlit, litCount } = reducedSeen;
  if (litCount === 0 || !lit) {
    // A trace page that lights its own blocks and no `.region-active` has no
    // shared outline to compare; anything else lost its lit region.
    if (normalSeen.litCount > 0) note("reduced motion: no region is lit on the trace page after stepping");
  } else {
    // Only ghosts lit: their outline weight is fixed, so the colour check
    // below carries it.
    if (!reducedSeen.litGhostOnly && normalSeen.lit && !(lit.width > normalSeen.lit.width * 1.4)) {
      note(`reduced motion: the lit outline is ${lit.width}px, not heavier than the ${normalSeen.lit.width}px it has while pulsing`);
    }
    if (unlit) {
      if (!(lit.width > unlit.width)) note(`reduced motion: lit outline ${lit.width}px is not heavier than an unlit region's ${unlit.width}px`);
      if (lit.colour === unlit.colour) note(`reduced motion: lit and unlit outlines are the same colour (${lit.colour})`);
    }
  }
}

const moving = [...new Set(normalSeen.endless)];
const summary =
  `${hashes.length} routes under reduced motion; normal motion: ${normalSeen.litCount} lit, ${normalSeen.pulsing} pulsing` +
  (expectsPulse ? "" : `, no region pulse in this component (${moving.length ? moving.join("; ") : "nothing repeats"})`) +
  (expectsPulse && !reducedSeen?.lit ? "; the trace page lights no .region-active, outline not compared" : "") +
  (reducedSeen?.flowLines ? `; ${reducedSeen.flowArrowed} of ${reducedSeen.flowLines} flow lines arrowed` : "") +
  (reducedSeen?.lit ? `; still outline ${reducedSeen.lit.width}px against ${normalSeen.lit?.width ?? "?"}px` : "");
if (problems.length) {
  console.error(`[${component}] reduced_motion: FAIL (${summary})`);
  for (const p of problems) console.error("  - " + p);
  process.exit(1);
}
console.log(`[${component}] reduced_motion: ok (${summary})`);
