// Draw each hosted component's link-preview image: a 1200x630 PNG of its map
// thumbnail with its name and one-line description, written to
// <site>/<Component>/og.png. Run by scripts/build_site.sh; the PNGs are part
// of the generated site and are never committed.
//
//   node scripts/gen_og_images.mjs <site-dir> [Component ...]
//
// With no components named it draws one for every directory in the site's
// hosted.json. With SITE_BASE_URL set it also rewrites og:image in each built
// index.html to an absolute URL and adds og:url, for crawlers that refuse a
// relative path.
import { chromium } from "@playwright/test";
import { existsSync, readFileSync, writeFileSync, statSync } from "node:fs";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const repo = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const site = resolve(process.argv[2] ?? join(repo, "site"));
const named = process.argv.slice(3);
const W = 1200, H = 630;
const base = (process.env.SITE_BASE_URL ?? "").replace(/\/+$/, "");

const registry = JSON.parse(readFileSync(join(repo, "components.json"), "utf8")).components;
const byDir = new Map(registry.map((c) => [c.directory, c]));
const dirs = named.length ? named : JSON.parse(readFileSync(join(site, "hosted.json"), "utf8")).built;

const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const page_html = (c, svg) => `<!doctype html><meta charset="utf-8"><style>
  html,body{margin:0;width:${W}px;height:${H}px;background:#0a0e14;color:#cdd6e3;
    font-family:"Roboto","Helvetica Neue",Arial,sans-serif;overflow:hidden}
  .wrap{display:grid;grid-template-columns:560px 1fr;gap:48px;align-items:center;height:100%;padding:0 64px;box-sizing:border-box}
  .map{width:560px;height:350px;border-radius:4px;overflow:hidden;background:#0d1420}
  .map svg{width:100%;height:100%;display:block}
  h1{font-size:54px;line-height:1.1;margin:0 0 20px;font-weight:500;color:#fff;overflow-wrap:anywhere}
  p{font-size:25px;line-height:1.4;margin:0;color:#aab6c8;display:-webkit-box;-webkit-line-clamp:7;-webkit-box-orient:vertical;overflow:hidden}
  small{display:block;margin-top:22px;font-size:20px;color:#7a8aa0}
</style><div class="wrap"><div class="map">${svg}</div>
<div><h1>${esc(c.displayName)}</h1><p>${esc(c.description)}</p><small>DigitalTwinSim · ${esc(c.family)}</small></div></div>`;

let exe; try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {});
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const problems = [];
let drawn = 0;
for (const dir of dirs) {
  const c = byDir.get(dir);
  const out = join(site, dir);
  const thumb = join(repo, dir, "frontend", "public", "thumb.svg");
  if (!c || !existsSync(out)) { problems.push(`${dir}: not in the registry or not in the site`); continue; }
  if (!existsSync(thumb)) { problems.push(`${dir}: no thumb.svg (run scripts/gen_thumbnails.py)`); continue; }
  await page.setContent(page_html(c, readFileSync(thumb, "utf8")), { waitUntil: "load" });
  const png = join(out, "og.png");
  await page.screenshot({ path: png, clip: { x: 0, y: 0, width: W, height: H } });
  if (statSync(png).size < 2000) problems.push(`${dir}: og.png is suspiciously small`);
  drawn++;
  if (base) {
    const index = join(out, "index.html");
    let html = readFileSync(index, "utf8");
    const url = `${base}/${dir}/`;
    html = html.replace(/(<meta property="og:image" content=")[^"]*(")/, `$1${url}og.png$2`);
    if (!html.includes('property="og:url"')) {
      html = html.replace(/(<meta property="og:type"[^>]*>)/, `$1<meta property="og:url" content="${url}" />`);
    }
    writeFileSync(index, html);
  }
}
await browser.close();
console.log(`link-preview images: ${drawn} drawn at ${W}x${H}${base ? `, tags made absolute under ${base}` : ""}`);
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
