// Learn's prerequisite gates in a browser (DCI-335). Needs only the course
// pages, so the repo root served as files is enough, and so is the hosted
// site:
//
//   python3 -m http.server 6172 --directory . &
//   SITE_URL=http://127.0.0.1:6172 node e2e/learn_gates.check.mjs
//
// What it asserts:
//   - on "The short version", M4 opens with M2's and M3's own questions,
//     ahead of the objectives, and the module is open before either is answered;
//   - a wrong answer names the answer, offers the skipped module by link and
//     locks nothing; a right answer notes the idea as held;
//   - both answers are kept under progress.gates[track][module] and survive a
//     reload; the track page reads them out, and says "not yet asked" first;
//   - a progress record from before the field existed loads with no error;
//   - the two question-less tracks (failures, labs) show a link and no question;
//   - the full course shows no gate anywhere.
//
// Which modules a track skips is pinned by Learn/tests/test_prereqs.py; this
// file asks whether a reader can click it. ARTIFACTS, when set, receives
// screenshots in both themes.
import { chromium } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6172";
const shots = process.env.ARTIFACTS ?? "";
const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const courseJs = readFileSync(join(repo, "Learn", "course.js"), "utf8");
const course = JSON.parse(courseJs.slice(courseJs.indexOf("window.COURSE = ") + 16).trim().replace(/;$/, ""));
const byId = Object.fromEntries(course.modules.map((m) => [m.id, m]));
const KEY = "learn-progress-v1";

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);
const problems = [];
const expect = (ok, msg) => { if (!ok) problems.push(msg); };

async function context(seed, theme) {
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 }, deviceScaleFactor: 1 });
  await ctx.addInitScript(([key, value, th]) => {
    if (value !== null && !window.localStorage.getItem(key)) window.localStorage.setItem(key, value);
    if (th) window.localStorage.setItem("twin-theme", th);
  }, [KEY, seed === undefined ? null : JSON.stringify(seed), theme ?? null]);
  return ctx;
}

async function open(ctx, path) {
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const res = await page.goto(site + path, { waitUntil: "load" });
  expect(res && res.status() === 200, `${path}: HTTP ${res && res.status()}`);
  await page.waitForTimeout(200);
  expect(!errors.length, `${path}: ${errors.join("; ")}`);
  return page;
}

const stored = (page) => page.evaluate((k) => JSON.parse(window.localStorage.getItem(k) || "{}"), KEY);
const wrongOf = (m) => (m.predict.answer + 1) % m.predict.options.length;

// ---- the short version: M4 asks M2 and M3 -----------------------------------
{
  // An old record: modules only, no `gates`.
  const ctx = await context({ track: "full", modules: { M1: { predicted: 0, revealed: true, checks: {} } } });
  const page = await open(ctx, "/Learn/modules/m4.html#track=executive-overview");
  const gates = page.locator("section.gate");
  expect((await gates.count()) === 2, `short version M4: ${await gates.count()} gates, wanted 2`);
  const ids = await gates.evaluateAll((els) => els.map((e) => e.getAttribute("data-gate")));
  expect(ids.join() === "M2,M3", `short version M4: gates for ${ids.join()}, wanted M2,M3`);
  const before = await page.evaluate(() => {
    const gate = document.querySelector("section.gate");
    const heads = [...document.querySelectorAll("h2")];
    const objectives = heads.find((h) => h.textContent === "What you will be able to do");
    const predict = heads.find((h) => h.textContent === "Predict before you play");
    return !!gate && !!objectives && !!predict &&
      !!(gate.compareDocumentPosition(objectives) & Node.DOCUMENT_POSITION_FOLLOWING);
  });
  expect(before, "short version M4: the gates are not ahead of the objectives, or the module did not open");
  if (shots) await page.screenshot({ path: join(shots, "learn-gate-light.png"), fullPage: false });

  // Wrong on M2: the answer, the offer, and nothing locked.
  const g2 = gates.nth(0);
  await g2.locator(`input[value="${wrongOf(byId.M2)}"]`).check();
  await g2.getByRole("button", { name: "Commit my answer" }).click();
  expect(await g2.locator(".verdict.wrong").isVisible(), "M2 gate: a wrong answer shows no verdict");
  const route = g2.locator(".gate-route a");
  expect((await route.count()) === 1 && (await route.textContent()) === byId.M2.title, "M2 gate: no link to the skipped module");
  expect(((await route.getAttribute("href")) || "").startsWith("m2.html"), "M2 gate: the link does not open M2");
  // Right on M3.
  const g3 = gates.nth(1);
  await g3.locator(`input[value="${byId.M3.predict.answer}"]`).check();
  await g3.getByRole("button", { name: "Commit my answer" }).click();
  expect(await g3.locator(".verdict.right").isVisible(), "M3 gate: a right answer is not noted");
  expect((await g3.locator(".gate-route").count()) === 0, "M3 gate: a right answer still offers the module");
  // The module's own prediction is still there to commit: the gate forced nothing.
  expect(await page.locator("section.predict:not(.gate) button.primary").isEnabled(), "M4: its own prediction is not open");

  const state = await stored(page);
  const kept = state.gates && state.gates["executive-overview"];
  expect(kept && kept.M2 && kept.M2.right === false && kept.M2.predicted === wrongOf(byId.M2), "M2 miss not recorded");
  expect(kept && kept.M3 && kept.M3.right === true, "M3 answer not recorded");
  expect(state.modules && state.modules.M1 && state.modules.M1.predicted === 0, "the old record's modules were lost");
  if (shots) await page.screenshot({ path: join(shots, "learn-gate-answered-light.png"), fullPage: false });

  await page.reload({ waitUntil: "load" });
  expect(await page.locator("section.gate .verdict").count() === 2, "the gate answers did not survive a reload");
  await page.close();

  // The track page reads them out.
  const home = await open(ctx, "/Learn/index.html#track=executive-overview");
  const lines = await home.locator("ul.assumes li").evaluateAll((els) => els.map((e) => [e.getAttribute("data-assumes"), e.textContent]));
  const line = Object.fromEntries(lines);
  expect(lines.length === 5, `short version home: ${lines.length} assumed modules, wanted 5`);
  expect((line.M2 || "").endsWith("you missed its question"), `home M2 line: ${line.M2}`);
  expect((line.M3 || "").endsWith("you answered its question right"), `home M3 line: ${line.M3}`);
  expect((line.M6 || "").endsWith("not yet asked"), `home M6 line: ${line.M6}`);
  if (shots) await home.screenshot({ path: join(shots, "learn-assumes-light.png"), fullPage: false });
  await home.close();
  await ctx.close();
}

// ---- dark theme screenshot ---------------------------------------------------
if (shots) {
  const ctx = await context(undefined, "dark");
  const page = await open(ctx, "/Learn/modules/m4.html#track=executive-overview");
  await page.screenshot({ path: join(shots, "learn-gate-dark.png"), fullPage: false });
  await page.close();
  await ctx.close();
}

// ---- tracks with no prediction link and do not ask ----------------------------
for (const [track, mod, skippedId] of [["what-goes-wrong", "m4", "M3"], ["labs", "m3", "M2"]]) {
  const ctx = await context();
  const page = await open(ctx, `/Learn/modules/${mod}.html#track=${track}`);
  expect((await page.locator("section.gate").count()) === 0, `${track} ${mod}: a question-less track asked a gate question`);
  const link = page.locator("p.gate-links a");
  expect((await link.count()) === 1 && (await link.textContent()) === byId[skippedId].title, `${track} ${mod}: no link to ${skippedId}`);
  await page.close();
  await ctx.close();
}

// ---- the full course has nothing to ask ---------------------------------------
{
  const ctx = await context();
  for (const s of course.tracks.find((t) => t.id === "full").steps) {
    const page = await open(ctx, `/Learn/modules/${s.module.toLowerCase()}.html#track=full`);
    expect((await page.locator("section.gate, p.gate-links").count()) === 0, `full ${s.module}: a gate on the whole course`);
    await page.close();
  }
  const home = await open(ctx, "/Learn/index.html#track=full");
  expect((await home.locator("ul.assumes").count()) === 0, "full course home: an 'Assumes' line");
  await home.close();
  await ctx.close();
}

await browser.close();
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log("learn gates ok: short-version M4 asks M2 and M3, a miss offers the module, the record keeps both, " +
            "question-less tracks link, the full course asks nothing");
