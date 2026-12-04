// A fast survey of every route of many components, in one browser: the page
// chrome's colour contrast in either theme, or the phone layout.
//
//   node e2e/chrome_survey.cjs <light|dark|mobile> <out.json> <Component ...>
//
// It reads each component's frontend/smoke.json and visits every route on an
// already-running static site (scripts/build_site.sh, then any static server;
// SURVEY_BASE, default http://127.0.0.1:6170, with each twin under /<Component>/).
//
//   light, dark   axe's color-contrast rule, with the two colours and the ratio
//   mobile        390x844 touch: sideways scroll, and the manifest's playback
//                 control (44 px, and a tap changes what it should)
//
// This is a survey, not the gate. The gate is e2e/smoke.spec.ts, run by
// scripts/smoke.sh --dark / --mobile, which is the same checks done properly
// (it polls, so a slow engine is not a false "tap did nothing") but starts a
// browser per component and takes hours for all of them. Use this to find
// what to look at; SURVEY_WORKERS (default 5) pages run at once.
const { chromium } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
const fs = require("fs");
const [mode, out, ...comps] = process.argv.slice(2);
const BASE = process.env.SURVEY_BASE || "http://127.0.0.1:6170";
(async () => {
  const b = await chromium.launch();
  const ctxOpts = mode === "mobile"
    ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }
    : { viewport: { width: 1440, height: 900 }, colorScheme: mode };
  const jobs = [];
  for (const c of comps) {
    const man = JSON.parse(fs.readFileSync(`${c}/frontend/smoke.json`, "utf8"));
    for (const r of man.routes) jobs.push({ c, r });
  }
  const results = [];
  let next = 0;
  async function worker() {
    const ctx = await b.newContext(ctxOpts);
    while (next < jobs.length) {
      const { c, r } = jobs[next++];
      const page = await ctx.newPage();
      const rec = { c, hash: r.hash, name: r.name || "", problems: [] };
      try {
        await page.goto(`${BASE}/${c}/${r.hash}`, { waitUntil: "load" });
        for (const sel of r.visible || []) await page.locator(sel).first().waitFor({ state: "visible", timeout: 15000 }).catch(() => rec.problems.push(`not visible: ${sel}`));
        await page.waitForLoadState("networkidle", { timeout: 4000 }).catch(() => {});
        await page.waitForTimeout(250);
        if (mode === "mobile") {
          const o = await page.evaluate(() => {
            const vw = document.documentElement.clientWidth;
            const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
            if (sw <= vw + 1) return null;
            const clipped = (el) => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) { const s = getComputedStyle(p); if (s.overflowX !== "visible" || s.position === "fixed") return true; } return false; };
            const cul = [];
            for (const el of Array.from(document.querySelectorAll("body *"))) {
              const q = el.getBoundingClientRect();
              if (q.width > 0 && q.right > vw + 1 && !clipped(el)) { cul.push(`${el.tagName.toLowerCase()}${typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/).join(".") : ""}@${Math.round(q.right)}`); if (cul.length >= 5) break; }
            }
            return `overflow ${sw}/${vw}: ${cul.join("; ")}`;
          });
          if (o) rec.problems.push(o);
          if (r.play) {
            const click = page.locator(r.play.click).first();
            await click.scrollIntoViewIfNeeded().catch(() => {});
            const box = await click.boundingBox().catch(() => null);
            if (!box) rec.problems.push("play target not found");
            else if (Math.min(box.width, box.height) < 44 && await click.evaluate((el) => el instanceof HTMLElement && el.matches("button, a, input, select, [role=button]"))) rec.problems.push(`touch target ${Math.round(box.width)}x${Math.round(box.height)}`);
            else {
              const watch = page.locator(r.play.watch).first();
              const before = await watch.innerText().catch(() => "");
              for (let i = 0; i < (r.play.times || 1); i++) { await click.tap().catch((e) => rec.problems.push("tap failed: " + String(e).slice(0, 80))); await page.waitForTimeout(150); }
              await page.waitForTimeout(600);
              const after = await watch.innerText().catch(() => "");
              if (after === before) { await page.waitForTimeout(2500); if ((await watch.innerText().catch(() => "")) === before) rec.problems.push("tap did nothing"); }
            }
          }
        } else {
          const res = await new AxeBuilder({ page }).withRules(["color-contrast"]).analyze();
          for (const v of res.violations) for (const n of v.nodes) {
            const d = (n.any[0] && n.any[0].data) || {};
            rec.problems.push(`${n.target.join(" ")} fg=${d.fgColor} bg=${d.bgColor} ratio=${d.contrastRatio} :: ${n.html.slice(0, 100).replace(/\s+/g, " ")}`);
          }
        }
      } catch (e) { rec.problems.push("ERROR " + String(e).slice(0, 200)); }
      results.push(rec);
      await page.close();
    }
    await ctx.close();
  }
  await Promise.all(Array.from({ length: +(process.env.SURVEY_WORKERS || 5) }, worker));
  await b.close();
  fs.writeFileSync(out, JSON.stringify(results, null, 1));
  const bad = results.filter((r) => r.problems.length);
  console.log(`${mode}: ${results.length} routes, ${bad.length} with problems, in ${new Set(bad.map((r) => r.c)).size} of ${comps.length} components`);
})();
