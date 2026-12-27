// Record a twin's guided tour to video, and its signature step to a short loop.
// Run through scripts/record_tour.sh, which starts the twin; or directly when
// the twin is already up:
//
//   BASE_URL=http://127.0.0.1:5175 node scripts/record_tour.mjs DellPowerStore
//     [--fps 10] [--width 1440] [--height 1400] [--loop-only] [--verify] [--out media/DellPowerStore]
//
// Output (media/ is generated and gitignored):
//   media/<Twin>/tour.webm        the whole tour, captions on, narration off
//   media/<Twin>/signature.webp   the signature step, a few seconds, looping
//   media/<Twin>/tour.json        what was recorded: durations, frame counts, sizes, a digest
//
// The recording is not a screen capture. The page's clock is Playwright's fake
// clock: the script advances it one frame's worth of milliseconds, takes a
// screenshot, and repeats, so the tour player's requestAnimationFrame timeline
// sees exactly the same times on every run. CSS transitions and animations run
// on the browser's real clock and would differ between runs, so they are
// switched off for the recording; what moves is what the player moves itself
// (the camera, the layer peel, the cursor). --verify records the signature
// loop twice and fails unless every frame is byte-identical.
import { chromium } from "@playwright/test";
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repo = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const argv = process.argv.slice(2);
const twin = argv.find((a) => !a.startsWith("--") && argv[argv.indexOf(a) - 1]?.startsWith("--") !== true) ?? argv[0];
const opt = (name, fallback) => { const i = argv.indexOf(`--${name}`); return i >= 0 ? argv[i + 1] : fallback; };
const flag = (name) => argv.includes(`--${name}`);
if (!twin || twin.startsWith("--")) { console.error("usage: record_tour.mjs <Twin> [--fps N] [--loop-only] [--verify]"); process.exit(2); }

const FPS = Number(opt("fps", 10));
// The page's size, not the video's: the frame is the tour's stage inside it.
const W = Number(opt("width", 1440)), H = Number(opt("height", 1400));
const LOOP_FPS = 8, LOOP_W = 900, LOOP_MAX_MS = 6000, LOOP_LEAD_MS = 1500, LOOP_LIMIT = 3_000_000;
const TAIL_MS = 500;                      // held on the last frame, so the ending is not cut
const frameMs = 1000 / FPS;

const comp = JSON.parse(readFileSync(join(repo, "components.json"), "utf8")).components
  .find((c) => c.directory === twin || c.name === twin);
if (!comp) { console.error(`${twin}: not in components.json`); process.exit(2); }
const base = (process.env.BASE_URL ?? `http://127.0.0.1:${comp.frontendPort}`).replace(/\/+$/, "");
const out = resolve(opt("out", join(repo, "media", comp.directory)));
mkdirSync(out, { recursive: true });

// The signature step is the one the twin's smoke manifest pins as tour-signature.
const smoke = JSON.parse(readFileSync(join(repo, comp.directory, "frontend", "smoke.json"), "utf8"));
const sigRoute = smoke.routes.find((r) => r.name === "tour-signature") ??
  smoke.routes.find((r) => /^#tour\/./.test(r.hash ?? ""));
if (!sigRoute) { console.error(`${twin}: no #tour/<id> route in frontend/smoke.json`); process.exit(2); }
const signatureId = sigRoute.hash.replace(/^#tour\//, "");

const tourRes = await fetch(`${base}/api/tour`);
if (!tourRes.ok) { console.error(`${base}/api/tour answered ${tourRes.status}; is the twin running?`); process.exit(2); }
const steps = (await tourRes.json()).tour.steps;
const totalMs = steps.reduce((t, s) => t + s.durationMs, 0);
const signature = steps.find((s) => s.id === signatureId);
if (!signature) { console.error(`${twin}: tour has no step ${signatureId}`); process.exit(2); }

function ffmpegPath() {
  const sys = spawnSync("which", ["ffmpeg"], { encoding: "utf8" }).stdout.trim();
  if (sys) return sys;
  const cache = join(homedir(), ".cache", "ms-playwright");
  for (const d of existsSync(cache) ? readdirSync(cache).sort().reverse() : []) {
    const p = join(cache, d, "ffmpeg-linux");
    if (d.startsWith("ffmpeg-") && existsSync(p)) return p;
  }
  return "";
}

let exe; try { exe = chromium.executablePath(); } catch { exe = ""; }
const browser = await chromium.launch(
  exe && existsSync(exe) ? {} : existsSync("/usr/bin/google-chrome") ? { executablePath: "/usr/bin/google-chrome" } : {});

// A page on the fake clock, paused at the tour (or one step of it), ready to play.
async function open(hash, width, height) {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, reducedMotion: "no-preference" });
  const page = await context.newPage();
  await page.clock.install({ time: new Date("2026-01-01T00:00:00Z") });
  await page.goto(`${base}/${hash}`, { waitUntil: "load" });
  await page.locator(".tour-caption").first().waitFor({ state: "visible", timeout: 30_000 });
  await page.evaluate(() => document.fonts.ready);
  await page.addStyleTag({ content: "*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important}" });
  await page.clock.pauseAt(new Date("2026-01-01T00:10:00Z"));
  return { context, page };
}

// Start playing with the captions drawn on the diagram, and return the box to
// record: the tour's stage (the map, its photo inset and the caption), which is
// the tour itself. The controls and the side list are left out. Both sides are
// made even, which the video encoder requires.
async function play(page) {
  await page.getByRole("button", { name: "Captions on the diagram", exact: true }).first().click();
  await page.getByRole("button", { name: "Play", exact: true }).first().click();
  await page.clock.runFor(1);             // let the clicks' state changes render
  await page.locator(".tour-stage").first().scrollIntoViewIfNeeded();
  const box = await page.locator(".tour-stage").first().boundingBox();
  const even = (v) => Math.floor(v / 2) * 2;
  return { x: Math.round(box.x), y: Math.round(box.y), width: even(box.width), height: even(box.height) };
}

// The loop starts 1.5 s before the signature step, on the step before it, so
// it opens with the camera travelling in and the layers changing; a loop of
// the step alone is a still picture. It then holds the signature step.
async function recordLoop() {
  if (process.env.RECORD_DEBUG) console.log("loop: opening");
  const at = steps.findIndex((s) => s.id === signatureId);
  const before = at > 0 ? steps[at - 1] : null;
  const lead = before ? Math.min(LOOP_LEAD_MS, before.durationMs) : 0;
  const { context, page } = await open(`#tour/${before ? before.id : signatureId}`, LOOP_W, H);
  const ms = lead + Math.min(signature.durationMs, LOOP_MAX_MS - lead);
  const n = Math.round(ms * LOOP_FPS / 1000);
  const frames = [];
  const clip = await play(page);
  if (process.env.RECORD_DEBUG) console.log("loop: playing, fast-forwarding", before ? before.durationMs - lead : 0);
  if (before) await page.clock.runFor(before.durationMs - lead);
  if (process.env.RECORD_DEBUG) console.log("loop: capturing", n);
  for (let i = 0; i < n; i++) {
    frames.push(await page.screenshot({ type: "png", clip }));
    await page.clock.runFor(1000 / LOOP_FPS);
  }
  await context.close();
  const distinct = new Set(frames.map((f) => createHash("sha256").update(f).digest("hex"))).size;
  return { frames, ms, clip, distinct, digest: createHash("sha256").update(Buffer.concat(frames.map((f) => createHash("sha256").update(f).digest()))).digest("hex") };
}

// A first load right after the dev server starts is slower and can paint in a
// different order (the server is still compiling), which showed up as a few
// differing frames on the first recording only. Load once and throw it away.
{ const warm = await open(`#tour/${signatureId}`, LOOP_W, H); await warm.context.close(); }

const problems = [];
const record = { twin: comp.directory, signatureStep: signatureId, tourMs: totalMs, steps: steps.length,
                 page: { width: W, height: H }, narration: "off", captions: "on the diagram" };

// --- the signature loop -----------------------------------------------------
const loop = await recordLoop();
if (flag("verify")) {
  const again = await recordLoop();
  const same = again.frames.length === loop.frames.length && again.frames.every((f, i) => f.equals(loop.frames[i]));
  console.log(`verify: two recordings of the signature loop are ${same ? "byte-identical" : "DIFFERENT"} (${loop.frames.length} frames)`);
  if (!same) {
    const differing = loop.frames.map((f, i) => (again.frames[i] && f.equals(again.frames[i]) ? -1 : i)).filter((i) => i >= 0);
    problems.push(`two recordings of the signature loop differ in ${differing.length} of ${loop.frames.length} frames (first: ${differing.slice(0, 8).join(", ")})`);
    if (process.env.RECORD_DEBUG) {
      mkdirSync(process.env.RECORD_DEBUG, { recursive: true });
      const i = differing[0];
      writeFileSync(join(process.env.RECORD_DEBUG, `a-${i}.png`), loop.frames[i]);
      if (again.frames[i]) writeFileSync(join(process.env.RECORD_DEBUG, `b-${i}.png`), again.frames[i]);
      writeFileSync(join(process.env.RECORD_DEBUG, `a-last.png`), loop.frames[loop.frames.length - 1]);
    }
  }
  record.verifiedIdentical = same;
}
const tmp = join(out, ".frames");
rmSync(tmp, { recursive: true, force: true });
mkdirSync(tmp);
loop.frames.forEach((f, i) => writeFileSync(join(tmp, `${String(i).padStart(4, "0")}.png`), f));
const webp = join(out, "signature.webp");
const enc = spawnSync("python3", [join(repo, "scripts", "static", "frames_to_webp.py"), tmp, webp,
                                  String(Math.round(1000 / LOOP_FPS)), String(LOOP_LIMIT)], { encoding: "utf8" });
rmSync(tmp, { recursive: true, force: true });
if (enc.status !== 0) problems.push(`signature loop: ${(enc.stderr || enc.stdout).trim()}`);
else {
  const bytes = statSync(webp).size;
  Object.assign(record, { loop: { file: "signature.webp", ms: loop.ms, frames: loop.frames.length, distinctFrames: loop.distinct,
                                   fps: LOOP_FPS, width: loop.clip.width, height: loop.clip.height, bytes, digest: loop.digest } });
  if (loop.distinct < 2) problems.push("the signature loop is a single still frame: nothing moved");
  if (bytes >= LOOP_LIMIT) problems.push(`signature loop is ${bytes} bytes; the limit is ${LOOP_LIMIT}`);
  console.log(`signature loop: ${signatureId}, ${loop.ms / 1000} s, ${loop.frames.length} frames (${loop.distinct} distinct), ${bytes} bytes`);
}

// --- the whole tour ---------------------------------------------------------
if (!flag("loop-only")) {
  const ffmpeg = ffmpegPath();
  if (!ffmpeg) problems.push("no ffmpeg found (system, or Playwright's in ~/.cache/ms-playwright); the tour video was not written");
  else {
    const webm = join(out, "tour.webm");
    const proc = spawn(ffmpeg, ["-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(FPS),
      "-i", "pipe:0", "-c:v", "vp8", "-b:v", "1500k", "-qmin", "4", "-qmax", "40", "-f", "webm", webm], { stdio: ["pipe", "inherit", "inherit"] });
    const done = new Promise((res) => proc.on("close", res));
    // If the encoder dies, stop feeding it: a write to a dead pipe never drains.
    let encoderGone = false;
    proc.on("exit", () => { encoderGone = true; });
    proc.stdin.on("error", () => { encoderGone = true; });
    const { context, page } = await open("#tour", W, H);
    const n = Math.ceil((totalMs + TAIL_MS) / frameMs);
    const clip = await play(page);
    record.frame = { width: clip.width, height: clip.height };
    for (let i = 0; i < n; i++) {
      const jpg = await page.screenshot({ type: "jpeg", quality: 88, clip });
      if (encoderGone) { problems.push("the video encoder stopped before the tour ended"); break; }
      if (!proc.stdin.write(jpg)) await new Promise((r) => { proc.stdin.once("drain", r); proc.once("exit", r); });
      await page.clock.runFor(frameMs);
      if (i % (FPS * 30) === 0 && i) console.log(`  ${Math.round(i / FPS)} s of ${Math.round(totalMs / 1000)} s`);
      if (process.env.RECORD_DEBUG && i % 20 === 0) console.log(`frame ${i} at ${Date.now() % 1000000}`);
    }
    // The player stops itself on the last step: the control reads Replay.
    const ended = await page.getByRole("button", { name: "Replay", exact: true }).count();
    if (!ended) problems.push("the tour had not finished when the recording stopped");
    await context.close();
    proc.stdin.end();
    const code = await done;
    if (code !== 0) problems.push(`ffmpeg exited ${code}`);
    else {
      const seconds = n / FPS;
      const bytes = statSync(webm).size;
      Object.assign(record, { video: { file: "tour.webm", frames: n, fps: FPS, seconds, bytes } });
      console.log(`tour: ${seconds.toFixed(1)} s recorded for a ${(totalMs / 1000).toFixed(1)} s tour, ${n} frames, ${bytes} bytes`);
      if (Math.abs(seconds - totalMs / 1000) > 1) problems.push(`recording is ${seconds.toFixed(1)} s; the tour states ${(totalMs / 1000).toFixed(1)} s`);
    }
  }
}
await browser.close();
writeFileSync(join(out, "tour.json"), JSON.stringify(record, null, 1) + "\n");
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log(`wrote ${out}`);
