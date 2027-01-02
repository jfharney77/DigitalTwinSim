import AxeBuilder from "@axe-core/playwright";
import { test, expect, type Page } from "@playwright/test";
import { existsSync, readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { applyAllowList, formatFindings, scanSvgContrast, type Allow, type Verdict } from "./svg_contrast";

// Generic, data-driven browser smoke test. Everything component-specific lives
// in <Component>/frontend/smoke.json; the schema is documented in e2e/README.md.

type Play = { click: string; watch: string; times?: number };
type Route = {
  hash: string;
  name?: string;
  svg?: boolean;
  visible?: string[];
  /** Waited for only on the desktop viewport, such as the second map of a comparison. */
  visibleOnDesktop?: string[];
  text?: string[];
  play?: Play;
  ignoreConsole?: string[];
};
type Manifest = {
  routes: Route[];
  ignoreConsole?: string[];
  ignoreApi?: string[];
  /** Vendor hosts this twin may show a live picture from (docs/IMAGE_PIPELINE.md). */
  livePictureHosts?: string[];
};
// The only hosts a manifest may name; the same list is LIVE_PICTURE_HOSTS in twinkit/poweredge.py.
const LIVE_HOSTS = new Set(["dl.dell.com"]);

// Playwright transpiles specs as CommonJS here (the root package.json has no
// "type": "module"), so __dirname is the e2e/ directory.
const here = __dirname;
const repo = resolve(here, "..");
const component = process.env.COMPONENT;
if (!component) throw new Error("set COMPONENT=<Dir> (scripts/smoke.sh does this)");
const manifestPath = process.env.SMOKE_MANIFEST
  ? resolve(process.env.SMOKE_MANIFEST)
  : join(repo, component, "frontend", "smoke.json");
const manifest: Manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
if (!Array.isArray(manifest.routes) || manifest.routes.length === 0) {
  throw new Error(`${manifestPath}: "routes" must be a non-empty array`);
}

// Text that only appears when a page has fallen over: the ErrorBoundary card
// (GPU) and the `.an-error` line every twin page renders when a fetch fails.
const FALLBACK_TEXT = /view hit an error|something went wrong/i;
const FALLBACK_SELECTOR = ".an-error";

// DCI-035: SVG labels against the shapes under them (axe files these under
// `incomplete` and the scan above never sees them). SMOKE_SVG_CONTRAST is
// off | report | enforce. Unset, every component is enforced, except one
// listed under "report" in e2e/svg_contrast.json, which must give a reason.
// SMOKE_SVG_CONTRAST_OUT=<dir> also writes each route's findings as JSON there.
const svgConfig: { enforce: string[]; report?: { component: string; reason: string }[]; allow: Allow[] } = JSON.parse(
  readFileSync(join(__dirname, "svg_contrast.json"), "utf8"),
);
for (const r of svgConfig.report ?? []) {
  if (!r.reason || r.reason.trim().length < 10) {
    throw new Error(`e2e/svg_contrast.json: report entry for ${r.component} needs a reason`);
  }
}
const svgMode =
  process.env.SMOKE_SVG_CONTRAST ??
  ((svgConfig.report ?? []).some((r) => r.component === component) ? "report" : "enforce");

function routeName(r: Route): string {
  if (r.name) return r.name;
  const h = r.hash.replace(/^#/, "").replace(/[^A-Za-z0-9_-]+/g, "_");
  return h || "root";
}

function collect(page: Page, ignoreApi: RegExp[]) {
  const problems: string[] = [];
  page.on("pageerror", (err) => problems.push(`uncaught page error: ${err.message}`));
  page.on("console", (msg) => {
    // The source URL rides along so ignoreConsole can target e.g. a hotlinked
    // image host that is unreachable offline ("Failed to load resource" alone
    // does not name the resource).
    const at = msg.location()?.url;
    if (msg.type() === "error") problems.push(`console.error: ${msg.text()}${at ? ` (at ${at})` : ""}`);
  });
  const isApi = (url: string) => /^(\/[^/]+)?\/api(-static)?\//.test(new URL(url).pathname);
  page.on("response", (res) => {
    const url = res.url();
    if (isApi(url) && res.status() >= 400 && !ignoreApi.some((re) => re.test(url))) {
      problems.push(`api ${res.status()}: ${res.request().method()} ${url}`);
    }
  });
  // Nothing is hotlinked: every image a page shows is a file the site serves
  // itself (docs/IMAGE_PIPELINE.md). An image asked of any other host fails the route.
  page.on("request", (req) => {
    if (req.resourceType() !== "image") return;
    const url = req.url();
    if (!/^https?:/i.test(url)) return; // data: and blob: never leave the page
    let pageHost = "";
    try { pageHost = new URL(page.url()).host; } catch { /* about:blank before the first navigation */ }
    const host = new URL(url).host;
    if ((manifest.livePictureHosts ?? []).includes(host) && LIVE_HOSTS.has(host)) return;
    if (pageHost && host !== pageHost) problems.push(`third-party image request: ${url}`);
  });
  page.on("requestfailed", (req) => {
    const url = req.url();
    const why = req.failure()?.errorText ?? "failed";
    // Aborts happen when a test ends with an open stream (SSE); not a fault.
    if (isApi(url) && !/ERR_ABORTED|aborted/i.test(why) && !ignoreApi.some((re) => re.test(url))) {
      problems.push(`api request failed (${why}): ${req.method()} ${url}`);
    }
  });
  return problems;
}

for (const route of manifest.routes) {
  const name = routeName(route);
  // The title carries the route's name when it has one, so two routes on the
  // same hash (two checks of the landing page) do not collide as duplicates.
  const title = `${component} ${route.hash || "/"}${route.name ? ` (${route.name})` : ""}`;
  test(title, async ({ page }) => {
    const ignoreApi = (manifest.ignoreApi ?? []).map((s) => new RegExp(s));
    // The skin's webfont is hotlinked from Google Fonts. On a machine with no
    // internet the stylesheet fails and the page renders in the fallback font —
    // a fact about the network, not about the twin, so it is not a smoke failure.
    const ignoreConsole = ["fonts\\.googleapis\\.com", ...(manifest.ignoreConsole ?? []),
                           ...(route.ignoreConsole ?? [])].map(
      (s) => new RegExp(s),
    );
    const problems = collect(page, ignoreApi);
    // A live picture is answered here with a plain stand-in, so the run needs no
    // internet and never depends on the vendor's server being up. SMOKE_LIVE=<dir>
    // answers with <dir>/<last path segment> instead, to look at real alignment.
    for (const host of manifest.livePictureHosts ?? []) {
      await page.route(`https://${host}/**`, (r) => {
        const dir = process.env.SMOKE_LIVE;
        const file = dir ? join(dir, new URL(r.request().url()).pathname.split("/").pop() ?? "") : "";
        if (file && existsSync(file)) return r.fulfill({ path: file });
        return r.fulfill({
          contentType: "image/svg+xml",
          body: '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="900"><rect width="1200" height="900" fill="#8a94a3"/></svg>',
        });
      });
    }
    const scheme = process.env.SMOKE_COLOR_SCHEME;
    if (scheme === "dark" || scheme === "light") await page.emulateMedia({ colorScheme: scheme });

    // SMOKE_PATH: the sub-path a statically hosted twin lives under (scripts/smoke_static.sh).
    await page.goto((process.env.SMOKE_PATH ?? "/") + route.hash, { waitUntil: "load" });

    // Wait for the manifest's anchors first: they are the "page has rendered" signal.
    const onPhone = test.info().project.name === "mobile";
    for (const sel of [...(route.visible ?? []), ...(onPhone ? [] : route.visibleOnDesktop ?? [])]) {
      await expect(page.locator(sel).first(), `visible: ${sel}`).toBeVisible();
    }
    for (const t of route.text ?? []) {
      // Only what a reader can see: an SVG <title> with the same words comes first in the page and is never visible.
      await expect(page.getByText(t, { exact: false }).filter({ visible: true }).first(), `text: ${t}`).toBeVisible();
    }
    // Let in-flight fetches settle; SSE-backed pages never go idle, so cap it.
    await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => {});
    await page.waitForTimeout(300);

    const bodyText = (await page.locator("body").innerText()).trim();
    expect(bodyText.length, "page body is empty").toBeGreaterThan(20);

    await expect(page.getByText(FALLBACK_TEXT), "error fallback is showing").toHaveCount(0);
    const visibleErrors = await page.locator(FALLBACK_SELECTOR).filter({ visible: true }).allInnerTexts();
    expect(visibleErrors, `${FALLBACK_SELECTOR} is showing`).toEqual([]);

    if (route.svg) {
      // A diagram, not an icon: at least one visible <svg> of real size.
      // A phone shrinks a wide strip, such as a switch's front, to a third.
      const least = onPhone ? 24 : 80;
      const big = await page.locator("svg").evaluateAll((els, h) =>
        els.some((el) => {
          const r = el.getBoundingClientRect();
          return r.width >= 100 && r.height >= h;
        }), least);
      expect(big, `expected a diagram <svg> (>=100x${least}) on this page`).toBe(true);
    }

    // The phone project (future_enhancements/20): 390 px wide, touch. A route
    // that scrolls sideways fails; an element that scrolls inside itself (a
    // wide table in an overflow-x container) does not count.
    const mobile = test.info().project.name === "mobile";
    if (mobile) {
      const overflow = await page.evaluate(() => {
        const vw = document.documentElement.clientWidth;
        const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
        if (sw <= vw + 1) return null;
        // Name what sticks out, so the failure says where to look.
        const clipped = (el: Element) => {
          for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
            const s = getComputedStyle(p);
            if (s.overflowX !== "visible" || s.position === "fixed") return true;
          }
          return false;
        };
        const culprits: string[] = [];
        for (const el of Array.from(document.querySelectorAll<HTMLElement>("body *"))) {
          const r = el.getBoundingClientRect();
          if (r.width > 0 && r.right > vw + 1 && !clipped(el)) {
            const cls = typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/).join(".") : "";
            culprits.push(`${el.tagName.toLowerCase()}${cls} (right edge ${Math.round(r.right)})`);
            if (culprits.length >= 4) break;
          }
        }
        return `page is ${sw}px wide in a ${vw}px viewport: ${culprits.join("; ")}`;
      });
      expect(overflow, "the route scrolls horizontally at phone width").toBeNull();
    }

    // No page text under --text-min (11 px, packages/twin-ui/src/tokens.css).
    // Text inside an <svg> is in drawing units; a superscript is small on purpose.
    const small = await page.evaluate(() => {
      const found = new Map<string, string>();
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const el = walker.currentNode.parentElement;
        const text = walker.currentNode.textContent?.trim();
        if (!el || !text || el.closest("svg, sup, sub, script, style, noscript")) continue;
        const px = parseFloat(getComputedStyle(el).fontSize);
        if (px >= 10.99 || !el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
        const r = el.getBoundingClientRect();
        if (r.width <= 1 || r.height <= 1) continue; // text for screen readers only
        const cls = typeof el.className === "string" && el.className ? "." + el.className.trim().split(/\s+/).join(".") : "";
        const key = `${el.tagName.toLowerCase()}${cls} ${px}px`;
        if (!found.has(key)) found.set(key, `${key} ("${text.slice(0, 30)}")`);
      }
      return [...found.values()].slice(0, 8);
    });
    expect(small, "page text smaller than --text-min (11 px)").toEqual([]);

    // The opening state, before the route's play action moves the trace.
    const svgScans: { state: string; verdict: Verdict; ms: number }[] = [];
    const svgScan = async (state: string) => {
      if (svgMode === "off") return;
      const t0 = Date.now();
      try {
        svgScans.push({ state, verdict: await scanSvgContrast(page), ms: Date.now() - t0 });
      } catch (err) {
        // A scan that cannot run is a finding, never a crash of the route.
        const msg = `svg-text-contrast (${state}): the scan failed: ${(err as Error).message.split("\n")[0]}`;
        if (svgMode === "enforce") problems.push(msg);
        else console.log(`[svg] ${title}: ${msg}`);
      }
    };
    await svgScan("opening");

    if (route.play) {
      const watch = page.locator(route.play.watch).first();
      await expect(watch, `play.watch: ${route.play.watch}`).toBeVisible();
      const before = await watch.innerText();
      const click = page.locator(route.play.click).first();
      if (mobile) {
        // Operable by touch: a target a thumb can hit (44 px), then real taps.
        await click.scrollIntoViewIfNeeded();
        // A control (button, link, form field) must be thumb-sized; a part of
        // the diagram that happens to be clickable is whatever size it is drawn.
        // A link inside a sentence is as tall as its line (WCAG 2.5.8 excepts it).
        const isControl = await click.evaluate((el) => el instanceof HTMLElement && el.matches("button, a, input, select, [role=button]")
          && !(el.matches("p a") && getComputedStyle(el).display === "inline"));
        // A tick box is hit through its label.
        const label = click.locator('xpath=self::input[@type="checkbox" or @type="radio"]/ancestor::label[1]');
        const box = await ((await label.count()) ? label : click).boundingBox();
        if (isControl) {
          expect(box && Math.min(box.width, box.height), `touch target for "${route.play.click}" is under 44 px`).toBeGreaterThanOrEqual(44);
        }
      }
      for (let i = 0; i < (route.play.times ?? 1); i++) {
        if (mobile) await click.tap();
        else await click.click();
        await page.waitForTimeout(150);
      }
      await expect
        .poll(() => watch.innerText(), { message: `play: "${route.play.watch}" never changed from "${before}"` })
        .not.toBe(before);
      // Again after the trace has moved, so busy colours are sampled too
      // (250 ms lets the regions' 0.12 s colour transitions finish).
      if (svgMode !== "off") await page.waitForTimeout(250);
      await svgScan(`after play x${route.play.times ?? 1}`);
    }

    const out = process.env.SMOKE_ARTIFACTS ?? join(here, "artifacts", component!);
    mkdirSync(out, { recursive: true });
    // Twin pages scroll inside a container rather than the document, which
    // fullPage cannot see — so grow the viewport to the tallest scroller first.
    const tall = await page.evaluate(() => {
      let h = document.documentElement.scrollHeight;
      for (const el of Array.from(document.querySelectorAll<HTMLElement>("body *"))) {
        const o = getComputedStyle(el).overflowY;
        if ((o === "auto" || o === "scroll") && el.scrollHeight > el.clientHeight) {
          h = Math.max(h, el.scrollHeight + el.getBoundingClientRect().top);
        }
      }
      return Math.ceil(h);
    });
    const vp = page.viewportSize()!;
    if (tall > vp.height) await page.setViewportSize({ width: vp.width, height: Math.min(tall, 8000) });
    await page.screenshot({ path: join(out, `${name}.png`), fullPage: true });

    // Accessibility scan (future_enhancements/09 and /17). Every critical axe
    // violation fails the route, and so does any text under the WCAG AA
    // contrast ratio (4.5:1, 3:1 for large text). SMOKE_AXE=report prints the
    // findings without failing; SMOKE_AXE=off skips the scan. The colour
    // scheme is SMOKE_COLOR_SCHEME (light by default; smoke.sh --dark sets it).
    const axeMode = process.env.SMOKE_AXE ?? "enforce";
    if (axeMode !== "off") {
      const results = await new AxeBuilder({ page }).analyze();
      const failing = results.violations.filter((v) => v.impact === "critical" || v.id === "color-contrast");
      const lines = failing.map((v) => {
        const where = v.nodes.slice(0, 3).map((n) => n.target.join(" ")).join(" | ");
        return `axe ${v.id} (${v.impact}, ${v.nodes.length} node${v.nodes.length === 1 ? "" : "s"}): ${v.help} — ${where}`;
      });
      if (axeMode === "report") lines.forEach((l) => console.log(`[axe] ${title}: ${l}`));
      else problems.push(...lines);
    }

    if (svgMode !== "off") {
      const lines: string[] = [];
      const record: object[] = [];
      for (const s of svgScans) {
        const failing = applyAllowList(component!, name, s.verdict.failing, svgConfig.allow);
        lines.push(...formatFindings(s.state, failing));
        record.push({ state: s.state, ms: s.ms, checked: s.verdict.checked, faded: s.verdict.faded, failing, byEye: s.verdict.byEye });
      }
      const dir = process.env.SMOKE_SVG_CONTRAST_OUT;
      if (dir) {
        mkdirSync(dir, { recursive: true });
        const variant = [process.env.SMOKE_COLOR_SCHEME, test.info().project.name].filter(Boolean).join("-");
        writeFileSync(join(dir, `${component}.${variant}.${name}.json`),
          JSON.stringify({ component, route: route.hash, name, mode: svgMode, scans: record }, null, 1));
      }
      if (svgMode === "enforce") problems.push(...lines);
      else lines.forEach((l) => console.log(`[svg] ${title}: ${l}`));
    }

    const real = problems.filter((p) => !ignoreConsole.some((re) => re.test(p)));
    expect(real, "page errors / console errors / failed /api requests").toEqual([]);
  });
}
