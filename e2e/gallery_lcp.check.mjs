// The picture gallery on the root index (future_enhancements/07): on a
// throttled connection the page's largest contentful paint stays under
// 2.5 s, every built component's card carries a picture that loads, a photo
// thumbnail shows its credit, and the family and status chips filter the grid.
//
//   python3 -m http.server 6171 --bind 127.0.0.1 &        # the repo root, or site/
//   SITE_URL=http://127.0.0.1:6171 node e2e/gallery_lcp.check.mjs
//
// The throttle is Chrome's "Fast 4G" preset by default (9 Mbit/s down, 60 ms
// round trip, the profile Lighthouse calls a slow connection for desktop);
// LCP_PROFILE=slow4g uses 1.6 Mbit/s and 150 ms. LCP_BUDGET_MS overrides 2500.
import { chromium } from "@playwright/test";
import { existsSync } from "node:fs";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6170";
const budget = Number(process.env.LCP_BUDGET_MS ?? 2500);
const profiles = {
  fast4g: { downloadThroughput: (9_000_000 / 8), uploadThroughput: (1_500_000 / 8), latency: 60 },
  slow4g: { downloadThroughput: (1_600_000 / 8), uploadThroughput: (750_000 / 8), latency: 150 },
};
const profileName = process.env.LCP_PROFILE ?? "fast4g";
const profile = profiles[profileName];
if (!profile) { console.error(`unknown LCP_PROFILE ${profileName}`); process.exit(2); }

let exe; try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {});
const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
const page = await context.newPage();
const cdp = await context.newCDPSession(page);
await cdp.send("Network.enable");
await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
await cdp.send("Network.emulateNetworkConditions", { offline: false, ...profile });

const problems = [];
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.addInitScript(() => {
  window.__lcp = 0;
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) window.__lcp = Math.max(window.__lcp, e.startTime);
  }).observe({ type: "largest-contentful-paint", buffered: true });
});
const res = await page.goto(site + "/", { waitUntil: "load" });
if (!res || res.status() !== 200) { console.error(`/: HTTP ${res && res.status()}`); process.exit(1); }
await page.waitForSelector(".twin[data-family]");
await page.waitForTimeout(3000); // let the last candidate be reported before any input ends LCP
const lcp = await page.evaluate(() => window.__lcp);
if (!(lcp > 0)) problems.push("no largest-contentful-paint entry was reported");
else if (lcp > budget) problems.push(`largest contentful paint ${Math.round(lcp)} ms exceeds ${budget} ms (${profileName})`);

// The rest needs no throttle.
await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
const components = (await (await fetch(site + "/components.json")).json()).components;
const mustShow = components.filter((c) => ["reference", "built", "partial"].includes(c.status));
await page.evaluate(async () => {
  for (let y = 0; y < document.body.scrollHeight; y += 500) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 30)); }
});
await page.waitForLoadState("networkidle").catch(() => {});
const cards = await page.locator(".twin[data-family]").evaluateAll((els) => els.map((el) => {
  const img = el.querySelector(".thumb img");
  return {
    name: el.querySelector("h3")?.textContent ?? "",
    loaded: !!img && img.complete && img.naturalWidth > 0,
    kind: el.querySelector(".thumb .kind")?.textContent ?? "",
    credit: el.querySelector(".thumb .credit")?.textContent ?? "",
    label: el.getAttribute("aria-label") ?? "",
  };
}));
const byName = new Map(cards.map((c) => [c.name, c]));
for (const c of mustShow) {
  const card = byName.get(c.displayName ?? c.name);
  if (!card) { problems.push(`${c.name}: no card`); continue; }
  if (!card.loaded) problems.push(`${c.name}: its picture did not load`);
  if (c.thumbnail?.kind === "photo") {
    if (card.kind !== "Photo") problems.push(`${c.name}: a photo without the Photo badge`);
    if (!card.credit.includes(c.thumbnail.credit)) problems.push(`${c.name}: photo credit is not on the card`);
    if (!card.label.includes(c.thumbnail.credit)) problems.push(`${c.name}: photo credit is not in the card's accessible name`);
  } else if (card.kind !== "Map") problems.push(`${c.name}: a map without the Map badge`);
}

// Filter chips: one family, then one status, then both cleared.
const visible = () => page.locator(".twin[data-family]:not([hidden])").count();
const all = await visible();
const family = mustShow[0].family;
await page.locator(`#f-family button[data-value="${family}"]`).click();
const inFamily = await visible();
const expectFamily = mustShow.filter((c) => c.family === family).length;
if (inFamily !== expectFamily) problems.push(`family chip "${family}" shows ${inFamily} cards, expected ${expectFamily}`);
await page.locator('#f-status button[data-value="built"]').click();
const both = await visible();
const expectBoth = mustShow.filter((c) => c.family === family && c.status === "built").length;
if (both !== expectBoth) problems.push(`family "${family}" + status "built" shows ${both} cards, expected ${expectBoth}`);
await page.locator('#f-family button[data-value="all"]').click();
await page.locator('#f-status button[data-value="all"]').click();
if ((await visible()) !== all) problems.push("clearing both filters did not bring every card back");

if (errors.length) problems.push(`page errors: ${errors.join("; ")}`);
await browser.close();
console.log(`gallery: LCP ${Math.round(lcp)} ms on ${profileName} (budget ${budget}), ${cards.length} cards, ` +
  `${cards.filter((c) => c.kind === "Photo").length} photos, ${cards.filter((c) => c.kind === "Map").length} maps`);
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log("gallery ok");
