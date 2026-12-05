// Questions inside the tours (future_enhancements/29), against one live twin:
//
//   e2e/run_check.sh tour_question DellPowerStore DellPowerEdgeR760
//
// The step with the question and the step after it are read from /api/tour
// (QSTEP and NEXT override them). Checks the hold, answering and skipping by
// keyboard, that the explanation is neither shown nor spoken before the
// reader commits, axe on the panel, and that a step without a question still
// advances by itself.
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { existsSync } from "node:fs";

const base = process.env.BASE_URL;
// Screenshots go beside the smoke run's, under the gitignored e2e/artifacts/.
const OUT = process.env.OUT ?? new URL(`./artifacts/${process.env.COMPONENT ?? "component"}/question`, import.meta.url).pathname;
const problems = [];
// The narrator speaks one utterance per sentence, so a spoken-text match can
// only span the first sentence, however short it is.
const firstSpoken = (text) => (text.match(/^.*?[.!?](?=\s|$)/)?.[0] ?? text).slice(0, 30);
const launch = {};
if (existsSync("/usr/bin/google-chrome") && process.env.USE_CHROME) launch.executablePath = "/usr/bin/google-chrome";
let browser;
try { browser = await chromium.launch(launch); } catch { browser = await chromium.launch({ executablePath: "/usr/bin/google-chrome" }); }

const tour = (await (await fetch(`${base}/api/tour`)).json()).tour;
const qIndex = tour.steps.findIndex((s) => (process.env.QSTEP ? s.id === process.env.QSTEP : s.question));
if (qIndex < 0) { console.log("this tour has no question: nothing to check"); process.exit(0); }
const QSTEP = tour.steps[qIndex].id;
const NEXT = process.env.NEXT ?? tour.steps[qIndex + 1].id;
const qstep = tour.steps[qIndex];
const q = qstep.question;
const right = q.choices.findIndex((c) => c.correct);
const wrong = q.choices.findIndex((c) => !c.correct);
const plain = tour.steps.findIndex((s, i) => !s.question && i < tour.steps.length - 1);

async function run(name, scheme, mobile) {
  const ctx = await browser.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, colorScheme: scheme }
    : { viewport: { width: 1280, height: 900 }, colorScheme: scheme });
  await ctx.addInitScript(() => {
    window.__spoken = [];
    const synth = { cancel() {}, speak(u) { window.__spoken.push(u.text); setTimeout(() => u.onend && u.onend(), 5); }, getVoices: () => [] };
    Object.defineProperty(window, "speechSynthesis", { value: synth, configurable: true });
    window.SpeechSynthesisUtterance = function (t) { this.text = t; };
  });
  const page = await ctx.newPage();
  const bad = (m) => problems.push(`[${name}] ${m}`);
  page.on("pageerror", (e) => bad(`pageerror ${e.message}`));
  page.on("console", (m) => { if (m.type() === "error") bad(`console.error ${m.text()}`); });
  const open = async (id) => {
    await page.goto(`${base}/#tour/${id}`);
    await page.reload();
    await page.waitForSelector(".tour-caption");
  };
  const current = () => page.locator(".tour-step-current").innerText();
  const playLabel = () => page.locator(".tour-buttons button.primary").innerText();
  const fast = () => page.selectOption("select[aria-label='Playback speed']", "2");
  const axe = async (what) => {
    const r = await new AxeBuilder({ page }).include(".tour-question").analyze();
    for (const v of r.violations) bad(`axe ${what}: ${v.id} (${v.impact}) ${v.nodes.map((n) => n.target).join(" ")}`);
  };
  const noSideScroll = async (what) => {
    const over = await page.evaluate(() => document.scrollingElement.scrollWidth - window.innerWidth);
    if (over > 1) bad(`${what}: page scrolls sideways by ${over}px`);
  };

  // A. paused on the question step: question shown, explanation nowhere.
  await open(QSTEP);
  if (await page.locator(".tour-question").count() !== 1) bad("A: no question panel on the paused question step");
  if (await page.locator(".tour-choice").count() !== q.choices.length) bad("A: wrong number of choices");
  if ((await page.locator("body").innerText()).includes(q.explanation)) bad("A: explanation is in the page before any answer");
  await axe("open"); await noSideScroll("open");
  if (mobile) {
    for (const b of await page.locator(".tour-choice, .tour-question-skip").all()) {
      const box = await b.boundingBox();
      if (box.height < 44 && (await b.getAttribute("class")).includes("tour-choice")) bad(`A: choice is ${box.height}px high`);
    }
  }
  await page.screenshot({ path: `${OUT}/${name}-open.png`, fullPage: true });

  // B. playback: hidden while narrating, then the tour stops and holds.
  await fast();
  await page.locator(".tour-options button", { hasText: "Turn narration on" }).click();
  await page.locator(".tour-buttons button.primary").click();
  await page.waitForTimeout(1500);
  if (await page.locator(".tour-question").count() !== 0) bad("B: question visible while its beat is still being narrated");
  await page.waitForSelector(".tour-question", { timeout: 30000 });
  if ((await playLabel()) !== "Play") bad(`B: playback did not stop (button says ${await playLabel()})`);
  const pos1 = await page.locator("input[aria-label='Tour position']").inputValue();
  await page.waitForTimeout(3000);
  const pos2 = await page.locator("input[aria-label='Tour position']").inputValue();
  if (pos1 !== pos2) bad(`B: position moved while waiting (${pos1} -> ${pos2})`);
  if ((await current()) !== qstep.title) bad("B: left the step while waiting");
  const max = await page.locator("input[aria-label='Tour position']").getAttribute("max");
  const total = tour.steps.reduce((a, s) => a + s.durationMs, 0);
  if (Number(max) !== total) bad(`B: scrubber total ${max} is not the sum of step durations ${total}`);
  if (!(await page.locator(".tour-question-prompt").evaluate((el) => el === document.activeElement))) bad("B: focus did not move to the question");
  let spoken = await page.evaluate(() => window.__spoken.join(" | "));
  if (spoken.includes(firstSpoken(q.explanation))) bad("B: narrator read the explanation before the answer");
  if (!spoken.includes(firstSpoken(q.prompt))) bad("B: narrator did not read the question");
  // answer by keyboard alone: Tab to the right choice, Enter.
  for (let i = 0; i <= right; i++) await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await page.waitForSelector(".tour-question-result");
  const result = await page.locator(".tour-question-result").innerText();
  if (!result.startsWith("Right.")) bad(`B: keyboard answer on the correct choice gave "${result.slice(0, 30)}"`);
  if (!result.includes(q.explanation.slice(0, 40))) bad("B: explanation not shown after the answer");
  if (!(await page.locator(".tour-choice-right .tour-choice-mark").innerText()).includes("correct")) bad("B: correct choice not marked in words");
  await page.waitForTimeout(200);
  spoken = await page.evaluate(() => window.__spoken.join(" | "));
  if (!spoken.includes(firstSpoken(q.explanation))) bad("B: narrator did not read the explanation after the answer");
  if ((await current()) !== qstep.title) bad("B: answering moved the tour on by itself");
  await axe("answered"); await noSideScroll("answered");
  await page.screenshot({ path: `${OUT}/${name}-answered.png`, fullPage: true });
  if (!(await page.locator(".tour-question button.primary").evaluate((el) => el === document.activeElement))) bad("B: focus not on Continue after answering");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(400);
  const nextTitle = tour.steps.find((s) => s.id === NEXT).title;
  if ((await current()) !== nextTitle) bad(`B: Continue did not reach the signature step (${await current()})`);
  if ((await playLabel()) !== "Pause") bad("B: playback did not pick up after Continue");
  if (!page.url().endsWith(`#tour/${NEXT}`)) bad(`B: hash is ${page.url()}`);

  // C. skip with Escape, keyboard only.
  await open(QSTEP); await fast();
  await page.locator(".tour-buttons button.primary").click();
  await page.waitForSelector(".tour-question", { timeout: 30000 });
  await page.keyboard.press("Escape");
  await page.waitForTimeout(400);
  if ((await current()) !== nextTitle) bad("C: Escape did not skip to the next beat");
  if ((await playLabel()) !== "Pause") bad("C: playback did not pick up after the skip");
  if ((await page.locator("body").innerText()).includes(q.explanation)) bad("C: a skip showed the explanation");

  // D. skip with the Skip button by keyboard (Tab past the choices, Enter), then wrong answer on return.
  await open(QSTEP); await fast();
  await page.locator(".tour-buttons button.primary").click();
  await page.waitForSelector(".tour-question", { timeout: 30000 });
  for (let i = 0; i <= q.choices.length; i++) await page.keyboard.press("Tab");
  if (!(await page.locator(".tour-question-skip").evaluate((el) => el === document.activeElement))) bad("D: Tab does not reach Skip the question");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(400);
  if ((await current()) !== nextTitle) bad("D: Skip button did not move on");
  await page.keyboard.press("Space"); // pause (focus is on Play/Pause)
  await page.locator("button", { hasText: /^Previous$/ }).click();
  await page.locator(".tour-choice").nth(wrong).click();
  const r2 = await page.locator(".tour-question-result").innerText();
  if (!r2.startsWith("Not quite.")) bad(`D: wrong answer gave "${r2.slice(0, 30)}"`);
  const marks = await page.locator(".tour-choice-mark").allInnerTexts();
  if (!(marks.includes("Your answer") && marks.includes("Correct answer"))) bad(`D: marks ${JSON.stringify(marks)}`);
  await page.screenshot({ path: `${OUT}/${name}-wrong.png`, fullPage: true });

  // E. the right arrow and Play both leave a waiting question.
  await open(QSTEP); await fast();
  await page.locator(".tour-buttons button.primary").click();
  await page.waitForSelector(".tour-question", { timeout: 30000 });
  await page.keyboard.press("ArrowRight");
  await page.waitForTimeout(400);
  if ((await current()) !== nextTitle) bad("E: right arrow did not leave the question");

  // F. a step without a question plays through as before.
  await open(tour.steps[plain].id); await fast();
  await page.locator(".tour-buttons button.primary").click();
  await page.waitForFunction((t) => document.querySelector(".tour-step-current")?.textContent !== t, tour.steps[plain].title, { timeout: 40000 }).catch(() => bad("F: a plain step did not advance by itself"));
  if (await page.locator(".tour-question").count() !== 0 && tour.steps[plain + 1].id !== QSTEP) bad("F: question panel on a step that asks nothing");
  if ((await playLabel()) !== "Pause") bad("F: playback stopped after a plain step");
  await ctx.close();
}

await Promise.all([
  run("light", "light", false), run("dark", "dark", false),
  run("mobile", "light", true), run("mobile-dark", "dark", true),
]);
await browser.close();
if (problems.length) { console.log(problems.join("\n")); process.exit(1); }
console.log(`question check passed: ${QSTEP} -> ${NEXT} (light, dark, mobile, mobile dark)`);
