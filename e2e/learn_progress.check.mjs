// Portable progress in a real browser (future_enhancements/30): no backend,
// no twin, only the static Learn pages. Works against the hosted build or
// against the repository root:
//
//   python3 -m http.server 6172 --directory . --bind 127.0.0.1 &
//   SITE_URL=http://127.0.0.1:6172 node e2e/learn_progress.check.mjs
//
// What it asserts:
//   - progress made by clicking through a module (and a lab stop, with a
//     score) downloads as a file from progress.html, by keyboard alone,
//   - that file loaded into a clean browser profile restores the same
//     localStorage state, and the course home then shows the module done,
//   - an edited file is reported as changed and is not loaded until asked,
//   - a file from an older course version lists its unknown module,
//   - the class table shows one row per file, flags the edited one, names the
//     other course version, and lists a file it could not read,
//   - tour answers (DCI-059) held in the shared storage travel in the file,
//     come back on a clean profile, a twin's "Save my answers" file loads,
//     a format-1 file still loads, and the teacher page's Questions view
//     shows one row per question,
//   - both pages say "a record, not a credential", pass axe's contrast and
//     critical rules in light and dark, and the printed summary hides the
//     controls.
//
// The record logic itself is pinned by Learn/tests/test_progress.py under
// node. This file only asks whether a reader can actually do it.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { tmpdir } from "node:os";

const site = process.env.SITE_URL ?? "http://127.0.0.1:6172";
const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const courseJs = readFileSync(join(repo, "Learn", "course.js"), "utf8");
const course = JSON.parse(courseJs.slice(courseJs.indexOf("window.COURSE = ") + 16).trim().replace(/;$/, ""));
const first = course.modules[0];
const labModule = course.modules.find((m) => m.lab);
const work = mkdtempSync(join(tmpdir(), "learn-progress-"));
const KEY = "learn-progress-v1";
const TOUR_KEY = "twinsim-tour-answers-v1";
// What a twin's TourPlayer writes on the hosted site, where the twins and the
// course share one storage: first answers, keyed by twin/tour/step@qhash.
const tourAnswer = (twin, step, choice) => ({
  twin, tourId: "powerstore-tour", stepId: step, qhash: "0a1b2c3d", choice, correct: choice === 1,
  at: "2026-12-08", prompt: `What happens at ${step}?`, choices: ["This", "That", "Neither"], key: 1,
});
const TOUR_HELD = Object.fromEntries(
  [tourAnswer("DellPowerStore", "mirrored-ack", 1), tourAnswer("DellPowerStore", "front-bezel", 0)]
    .map((e) => [`${e.twin}/${e.tourId}/${e.stepId}@${e.qhash}`, e]),
);

let exe;
try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {},
);
const problems = [];
const expect = (ok, message) => { if (!ok) problems.push(message); };

// A fresh context is a clean browser profile: empty localStorage.
async function profile(options = {}) {
  return browser.newContext({ acceptDownloads: true, ...options });
}

// strict: the page must log no error at all. The module pages ping twins that
// are not running here, so their failed requests are not this check's concern.
async function open(context, path, strict = true) {
  const page = await context.newPage();
  page.on("pageerror", (e) => problems.push(`${path}: page error ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error" && strict) problems.push(`${path}: console ${m.text()}`);
  });
  const res = await page.goto(site + path, { waitUntil: "load" });
  expect(res && res.status() === 200, `${path}: HTTP ${res && res.status()}`);
  await page.waitForTimeout(200);
  return page;
}

const stored = (page) => page.evaluate((k) => JSON.parse(window.localStorage.getItem(k) || "null"), KEY);
const sorted = (v) => JSON.stringify(v, (_, x) =>
  x && typeof x === "object" && !Array.isArray(x) ? Object.fromEntries(Object.keys(x).sort().map((k) => [k, x[k]])) : x);

async function axe(page, where) {
  const results = await new AxeBuilder({ page }).analyze();
  for (const v of results.violations) {
    if (v.impact === "critical" || v.id === "color-contrast") {
      problems.push(`${where}: axe ${v.id} (${v.impact}, ${v.nodes.length} node(s)): ${v.help} at ${v.nodes[0].target.join(" ")}`);
    }
  }
}

// ---- earn some progress, then export it by keyboard --------------------------
const origin = await profile();
{
  const page = await open(origin, `/Learn/modules/${first.id.toLowerCase()}.html#track=full`, false);
  const predict = page.locator("section.predict:not(.failure):not(.gate)").first();
  await predict.locator(".option").first().click();
  await predict.locator("button.primary").click();
  await predict.locator("button", { hasText: "Show the answer" }).click();
  const checks = page.locator("section.checks .check");
  for (let i = 0; i < (await checks.count()); i++) {
    await checks.nth(i).locator("summary").click();
    await checks.nth(i).locator("button", { hasText: "Got it" }).click();
  }
  expect(/finished this module/.test(await page.locator("p.done-line").last().innerText()), `${first.id}: not finished after marking every check`);
  await page.close();
}
if (labModule) {
  const page = await open(origin, `/Learn/modules/${labModule.id.toLowerCase()}.html#track=labs`, false);
  await page.locator("section.lab button", { hasText: "I passed this lab" }).click();
  await page.locator("section.lab input.lab-score").fill("88");
  await page.locator("section.lab input.lab-score").press("Tab");
  await page.close();
}

let goodFile, goodText, originState;
{
  const page = await open(origin, "/Learn/progress.html");
  await page.evaluate(([k, v]) => window.localStorage.setItem(k, JSON.stringify(v)), [TOUR_KEY, TOUR_HELD]);
  await page.reload({ waitUntil: "load" });
  expect((await page.locator(".fact-tour-answers").innerText()) === "2", "progress.html: the tour answers held here are not counted");
  expect((await page.locator(".record-note").innerText()).includes("This is a record, not a credential."),
    "progress.html does not say it is a record, not a credential");
  expect((await page.locator(".level-control button").count()) === 5, "progress.html: no reading-level control");
  await page.locator('.level-control button[data-level="1"]').click();
  expect((await page.locator(".record-note").innerText()).includes("not a certificate"), "progress.html: the novice register did not switch");
  await page.locator('.level-control button[data-level="3"]').click();
  expect((await page.locator(`tr[data-module="${first.id}"]`).getAttribute("data-status")) === "done",
    `progress.html: ${first.id} is not shown as done`);
  if (labModule) {
    expect(/Passed, score 88/.test(await page.locator(`tr[data-module="${labModule.id}"]`).innerText()),
      `progress.html: ${labModule.id} does not show the lab passed with its score`);
  }
  await axe(page, "progress.html (light)");

  // Keyboard only: type the name, tab to the download button, press Enter.
  await page.locator("#learner-name").focus();
  await page.keyboard.type("Ada Example");
  let reached = false;
  for (let i = 0; i < 6 && !reached; i++) {
    await page.keyboard.press("Tab");
    reached = await page.evaluate(() => document.activeElement && document.activeElement.textContent === "Download progress file");
  }
  expect(reached, "progress.html: the download button is not reachable by Tab from the name field");
  const [download] = await Promise.all([page.waitForEvent("download"), page.keyboard.press("Enter")]);
  expect(download.suggestedFilename() === `learn-progress-ada-example-${new Date().toISOString().slice(0, 10)}.json`,
    `unexpected file name ${download.suggestedFilename()}`);
  goodFile = join(work, "good.json");
  await download.saveAs(goodFile);
  goodText = readFileSync(goodFile, "utf8");
  const record = JSON.parse(goodText);
  expect(record.format === "learn-progress" && /^sha256:[0-9a-f]{64}$/.test(record.contentHash), "the file carries no content hash");
  expect(/^sha256:[0-9a-f]{64}$/.test(record.course.hash), "the file carries no course hash");
  expect(record.learner === "Ada Example", "the file does not carry the name");
  expect(record.formatVersion === 2 && Array.isArray(record.tourAnswers) && record.tourAnswers.length === 2,
    "the file does not carry the tour answers");
  expect((await page.locator(".fact-course").innerText()).includes(record.course.hash.slice(7, 19)),
    "the summary does not state the course fingerprint the file carries");
  originState = await stored(page);

  // Print: the controls go, the summary and the sentence stay.
  await page.emulateMedia({ media: "print" });
  expect(!(await page.locator("button", { hasText: "Download progress file" }).isVisible()), "print: the buttons are still shown");
  expect(await page.locator(".record-table").isVisible(), "print: the summary table is hidden");
  expect(await page.locator(".record-note").isVisible(), "print: the record-not-credential note is hidden");
  expect(await page.locator(".fact-name").innerText() === "Ada Example", "print: the name is not on the summary");
  await page.emulateMedia({ media: "screen" });

  // Files for the other cases, made by the page's own code so their hashes
  // are right: an edited copy, and one earned on an older course version.
  const made = await page.evaluate(([text, key]) => {
    const P = window.LearnProgress;
    const edited = JSON.parse(text);
    const mods = edited.progress.modules;
    mods[Object.keys(mods)[0]].predicted = 0;
    mods["ZZ-added-by-hand"] = { revealed: true, done: true, checks: {} };
    const old = JSON.parse(JSON.stringify(window.COURSE));
    old.version = 0;
    old.modules.push({ ...old.modules[0], id: "X9", title: "A module since retired" });
    const state = JSON.parse(window.localStorage.getItem(key));
    state.modules.X9 = { predicted: 1, revealed: true, done: true, doneAt: "2026-06-02", checks: { 0: "got" } };
    state.learner = "Old Version";
    // A file from before tour answers existed: format 1, no tourAnswers.
    const v1 = JSON.parse(text);
    delete v1.tourAnswers;
    delete v1.contentHash;
    v1.formatVersion = 1;
    v1.learner = "Format One";
    v1.contentHash = P.hashOf(v1);
    return {
      edited: JSON.stringify(edited),
      older: P.serialise(P.exportRecord(old, state, { now: "2026-06-03T09:00:00.000Z" })),
      v1: P.serialise(v1),
    };
  }, [goodText, KEY]);
  writeFileSync(join(work, "v1.json"), made.v1);
  writeFileSync(join(work, "saved-answers.json"), JSON.stringify({
    format: "twinsim-tour-answers", formatVersion: 1, savedAt: "2026-12-09",
    tourAnswers: [tourAnswer("localhost:5175", "mirrored-ack", 0), tourAnswer("localhost:5175", "nvram", 2)],
  }));
  writeFileSync(join(work, "edited.json"), made.edited);
  writeFileSync(join(work, "older.json"), made.older);
  writeFileSync(join(work, "notes.json"), JSON.stringify({ hello: "world" }));
  await page.close();
}
await origin.close();

// ---- a clean profile: load the file, get the same state ------------------------
{
  const clean = await profile();
  const page = await open(clean, "/Learn/progress.html");
  expect((await stored(page)) === null, "the clean profile already holds progress");
  await page.locator("#progress-file").setInputFiles(goodFile);
  await page.locator(".import-done").waitFor({ timeout: 5000 }).catch(() => problems.push("clean import: no confirmation"));
  expect(/this version of the course/.test(await page.locator(".import-course").innerText()), "clean import: the course version is not confirmed");
  const after = await stored(page);
  expect(sorted(after) === sorted(originState),
    `clean import did not restore the state:\n  exported ${sorted(originState)}\n  restored ${sorted(after)}`);
  const answers = await page.evaluate((k) => JSON.parse(window.localStorage.getItem(k) || "null"), TOUR_KEY);
  expect(sorted(answers) === sorted(TOUR_HELD), `clean import did not restore the tour answers: ${sorted(answers)}`);
  await page.close();
  const home = await open(clean, "/Learn/index.html#track=full");
  const status = await home.locator("ul.modules li.module").first().locator(".status").innerText();
  expect(status === "Done", `course home after import shows "${status}" for ${first.id}`);
  expect((await home.locator('a[href="progress.html"]').count()) === 1 && (await home.locator('a[href="teacher.html"]').count()) === 1,
    "the course home does not link the progress record and the class table");
  await home.close();
  await clean.close();
}

// ---- an edited file is reported, and loads only when asked ------------------------
{
  const clean = await profile();
  const page = await open(clean, "/Learn/progress.html");
  await page.locator("#progress-file").setInputFiles(join(work, "edited.json"));
  await page.locator(".import-tampered").waitFor({ timeout: 5000 }).catch(() => problems.push("edited file: not reported as changed"));
  expect((await stored(page)) === null, "edited file: loaded without being asked");
  await page.locator("button", { hasText: "Load it anyway" }).click();
  await page.locator(".import-done").waitFor({ timeout: 5000 }).catch(() => problems.push("edited file: 'Load it anyway' did nothing"));
  expect((await page.locator('[data-unknown="ZZ-added-by-hand"]').count()) === 1, "edited file: the module this course lacks is not listed");
  await page.close();
  await clean.close();
}

// ---- an older course version: unknown modules listed, not dropped -------------------
{
  const clean = await profile({ colorScheme: "dark" });
  const page = await open(clean, "/Learn/progress.html");
  const ground = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(ground === "rgb(18, 20, 23)", `dark: the page ground is ${ground}`);
  await page.locator("#progress-file").setInputFiles(join(work, "older.json"));
  await page.locator(".import-done").waitFor({ timeout: 5000 }).catch(() => problems.push("older file: not loaded"));
  expect(/different version of the course/.test(await page.locator(".import-course").innerText()), "older file: not said to be from a different version");
  expect(/A module since retired \(X9\)/.test(await page.locator(".import-unknown").innerText()), "older file: the import report does not list X9");
  expect(/A module since retired \(X9\)\. Done\./.test(await page.locator('[data-unknown="X9"]').innerText()), "older file: the summary does not list X9 as done");
  const state = await stored(page);
  expect(state && state.modules && state.modules.X9 && state.modules.X9.done === true, "older file: X9 was dropped from the stored progress");
  await axe(page, "progress.html (dark, after import)");
  // Exported again from this browser, X9 and its title are still in the file.
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("button", { hasText: "Download progress file" }).click()]);
  const again = JSON.parse(readFileSync(await download.path(), "utf8"));
  expect(again.progress.modules.X9 && again.titles.X9 === "A module since retired", "older file: X9 is lost on the next export");
  await page.close();
  await clean.close();
}

// ---- a format-1 file loads as before; a twin's saved answers load too -----------------
{
  const clean = await profile();
  const page = await open(clean, "/Learn/progress.html");
  await page.locator("#progress-file").setInputFiles(join(work, "v1.json"));
  await page.locator(".import-done").waitFor({ timeout: 5000 }).catch(() => problems.push("format-1 file: not loaded"));
  const after = await stored(page);
  expect(after && after.learner === "Format One" && sorted(after.modules) === sorted(originState.modules),
    "format-1 file: the progress did not load unchanged");
  expect((await page.locator(".fact-tour-answers").innerText()) === "0", "format-1 file: tour answers appeared from nowhere");
  await page.locator("#progress-file").setInputFiles(join(work, "saved-answers.json"));
  await page.waitForFunction(() => /2 tour answers/.test(document.querySelector(".import-done")?.textContent || ""), null, { timeout: 5000 })
    .catch(() => problems.push("saved answers file: not loaded"));
  expect((await page.locator(".fact-tour-answers").innerText()) === "2", "saved answers file: the count did not change to 2");
  expect(sorted((await stored(page)).modules) === sorted(after.modules), "saved answers file: it changed module progress");
  await page.close();
  await clean.close();
}

// ---- the class table ---------------------------------------------------------------
for (const scheme of ["light", "dark"]) {
  const clean = await profile({ colorScheme: scheme });
  const page = await open(clean, "/Learn/teacher.html");
  expect((await page.locator(".record-note").innerText()).includes("This is a record, not a credential."),
    "teacher.html does not say it is a record, not a credential");
  await page.locator("#class-files").setInputFiles(["good.json", "edited.json", "older.json", "notes.json"].map((f) => join(work, f)));
  await page.locator(".class-table").waitFor({ timeout: 5000 }).catch(() => problems.push("class table: nothing drawn"));
  const rows = page.locator(".class-table tbody tr");
  expect((await rows.count()) === 3, `class table: ${await rows.count()} rows for three readable files`);
  expect((await page.locator('.class-table tbody tr[data-intact="no"]').count()) === 1, "class table: the edited file is not flagged");
  expect(/Changed after export/.test(await page.locator('.class-table tr[data-intact="no"] .cell-check').innerText()), "class table: no 'Changed after export'");
  const older = page.locator(".class-table tbody tr", { hasText: "Old Version" });
  expect(/^Different: version 0, fingerprint [0-9a-f]{12}$/.test(await older.locator(".cell-course").innerText()), "class table: the older course version is not named");
  expect(/A module since retired \(X9\): Done/.test(await older.locator(".cell-unknown").innerText()), "class table: X9 is not listed for the older file");
  const ada = page.locator('.class-table tbody tr[data-intact="yes"]', { hasText: "Ada Example" });
  expect((await ada.locator(".cell-finished").innerText()) === "1", "class table: Ada's finished count is not 1");
  expect(/notes\.json: This is not a Learn progress file/.test(await page.locator(".rejected").innerText()), "class table: the unreadable file is not listed");
  expect((await page.locator(".class-grid tbody tr").count()) === course.modules.length, "class grid: not one row per module");
  // Questions: two questions from the good file (and its edited copy), with
  // counts and no flag, since two readers are far fewer than ten.
  const questions = page.locator(".questions-table tbody tr");
  expect((await questions.count()) === 2, `questions view: ${await questions.count()} rows for two questions`);
  expect((await page.locator(".questions-view").innerText()).includes("questions, not readers"),
    "questions view: does not say it shows questions, not readers");
  expect(/Too few answers yet/.test(await questions.first().innerText()), "questions view: a question with two answers is not marked too few");
  expect((await page.locator('.questions-table a[href*="#tour/mirrored-ack"]').count()) === 1, "questions view: no link to the tour step");
  // The same file again is not a second row.
  await page.locator("#class-files").setInputFiles(goodFile);
  await page.waitForTimeout(300);
  expect((await rows.count()) === 3, "class table: a file loaded twice became two rows");
  await page.locator("#class-files").setInputFiles(join(work, "saved-answers.json"));
  await page.waitForTimeout(300);
  expect(/saved-answers\.json: This is one twin's saved tour answers/.test(await page.locator(".rejected").innerText()),
    "class table: a saved answers file is not turned away with a reason");
  expect((await clean.pages()[0].evaluate((k) => window.localStorage.getItem(k), KEY)) === null, "class table: loading files wrote to this browser's progress");
  await axe(page, `teacher.html (${scheme})`);
  if (process.env.ARTIFACTS) await page.screenshot({ path: join(process.env.ARTIFACTS, `teacher-${scheme}.png`), fullPage: true });
  await page.close();
  await clean.close();
}

await browser.close();
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`learn progress ok: exported ${first.id}${labModule ? " and the " + labModule.id + " lab" : ""}, ` +
            "restored on a clean profile, edited file reported, older-version module kept, class table drawn in light and dark");
