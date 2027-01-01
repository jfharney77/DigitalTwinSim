import { test, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";

// Keyboard-only use of a twin's map, and the reader's camera on it
// (future_enhancements/17 and /21). No mouse is used anywhere in the first
// test: every action is a key press.
//
//   scripts/smoke.sh <Component> --keyboard
//
// It reads the same frontend/smoke.json as the smoke spec: a route
// outside the tour whose `play` block presses Step (or else the first with a
// `play` block) says which button advances the trace
// and which element shows that it advanced.

type Play = { click: string; watch: string; times?: number };
type Route = { hash: string; name?: string; play?: Play };

const repo = resolve(__dirname, "..");
const component = process.env.COMPONENT;
if (!component) throw new Error("set COMPONENT=<Dir> (scripts/smoke.sh does this)");
const manifest: { routes: Route[] } = JSON.parse(
  readFileSync(join(repo, component, "frontend", "smoke.json"), "utf8"),
);
const base = process.env.SMOKE_PATH ?? "/";
const playable = manifest.routes.filter((r) => r.play && !r.hash.startsWith("#tour"));
// The Step button if a route plays it: the first `play` may be a tick box, which Enter does not press.
const route = playable.find((r) => r.play!.click.includes("'Step'")) ?? playable[0];
const tour = manifest.routes.find((r) => r.hash === "#tour");

const MAP = "svg.tw-map";
const focusedRegion = (page: Page) =>
  page.evaluate(() => {
    const el = document.activeElement;
    if (!el || !el.hasAttribute("data-map-region")) return null;
    return {
      id: el.getAttribute("data-map-region"),
      role: el.getAttribute("role"),
      name: el.getAttribute("aria-label"),
    };
  });

/** Press `key` until `done()` is true; fail after `limit` presses. */
async function pressUntil(page: Page, key: string, done: () => Promise<boolean>, limit: number, what: string) {
  for (let i = 0; i < limit; i++) {
    if (await done()) return;
    await page.keyboard.press(key);
  }
  expect(await done(), `${what} (after ${limit} presses of ${key})`).toBe(true);
}

const viewBox = (page: Page) => page.locator(MAP).first().getAttribute("viewBox");

/** The view box once the camera has stopped moving. */
async function settledViewBox(page: Page): Promise<string> {
  let last = await viewBox(page);
  for (let i = 0; i < 40; i++) {
    await page.waitForTimeout(120);
    const now = await viewBox(page);
    if (now === last) return now ?? "";
    last = now;
  }
  throw new Error("the camera never came to rest");
}

test.describe(`${component} by keyboard`, () => {
  test.skip(!route, "no route with a play block outside the tour in smoke.json");

  test("Tab reaches a region, its name is readable, arrows move, and the trace advances", async ({ page }) => {
    await page.goto(base + route!.hash, { waitUntil: "load" });
    const map = page.locator(MAP).first();
    await expect(map, "the map carries the accessible-map hook").toBeVisible();

    // The diagram itself: a role, a name, and a description generated from the data.
    await expect(map).toHaveAttribute("role", "application");
    expect((await map.getAttribute("aria-label"))?.trim().length ?? 0, "the map has a name").toBeGreaterThan(3);
    const describedBy = await map.getAttribute("aria-describedby");
    expect(describedBy, "the map points at a description").toBeTruthy();
    const description = await page.locator(`[id="${describedBy}"]`).innerText();
    expect(description, "the description lists regions").toMatch(/Regions: .+/);

    // Reach a region with Tab alone.
    await pressUntil(page, "Tab", async () => (await focusedRegion(page)) !== null, 80, "Tab never reached a map region");
    const first = (await focusedRegion(page))!;
    expect(first.role).toBe("button");
    expect(first.name?.trim().length ?? 0, "the focused region has a name").toBeGreaterThan(0);
    // The name is in the generated description too: both come from the anatomy.
    // A live reading after the label ("Sled 1: needs 20 % fan speed, bay") is not.
    const plain = first.name!.replace(/, lit on this step$/, "");
    const label = description.includes(plain) ? plain : plain.split(": ")[0];
    expect(description).toContain(label);

    // An arrow key moves to a neighbour (some direction must have one).
    let moved: Awaited<ReturnType<typeof focusedRegion>> = null;
    for (const key of ["ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"]) {
      await page.keyboard.press(key);
      const now = await focusedRegion(page);
      if (now && now.id !== first.id) {
        moved = now;
        break;
      }
    }
    expect(moved, "no arrow key moved focus to another region").not.toBeNull();
    expect(moved!.name?.trim().length ?? 0).toBeGreaterThan(0);

    // A map that plays a trace says what each step lights in a polite live
    // region. The physics maps colour by temperature or load instead: they
    // have no "lit" and no live region, and Enter there does whatever a click
    // on that region does (it may toggle a fan rather than select).
    const live = page.locator("[data-map-live]").first();
    const stepped = (await live.count()) > 0;

    if (stepped) await expect(live).toHaveAttribute("aria-live", "polite");
    // Where regions can be selected (they carry aria-pressed), Enter selects.
    const target = page.locator(`[data-map-region="${moved!.id}"]`).first();
    if (stepped && (await target.getAttribute("aria-pressed")) !== null) {
      await page.keyboard.press("Enter");
      await expect(target).toHaveAttribute("aria-pressed", "true");
    }

    // Advance the trace: Tab to the play control, press Enter.
    const liveBefore = stepped ? await live.innerText() : "";
    if (stepped) expect(liveBefore).toMatch(/Lit on this step|Nothing is lit/);
    const watch = page.locator(route!.play!.watch).first();
    const watchBefore = await watch.innerText();
    const control = page.locator(route!.play!.click).first();
    await pressUntil(
      page,
      "Tab",
      () => control.evaluate((el) => el === document.activeElement),
      200,
      `Tab never reached ${route!.play!.click}`,
    );
    let liveChanged = !stepped;
    for (let i = 0; i < 8 && (i === 0 || !liveChanged); i++) {
      await page.keyboard.press("Enter");
      await page.waitForTimeout(200);
      if (stepped) liveChanged = (await live.innerText()) !== liveBefore;
    }
    await expect
      .poll(() => watch.innerText(), { message: `"${route!.play!.watch}" never changed` })
      .not.toBe(watchBefore);
    expect(liveChanged, "the live region never announced a step's lit regions").toBe(true);
  });

  test("the reader's camera: keys zoom and pan, reset is exact, the wheel does not trap scroll", async ({ page }) => {
    await page.goto(base + route!.hash, { waitUntil: "load" });
    const map = page.locator(MAP).first();
    await expect(map).toBeVisible();
    test.skip((await page.locator(".tw-panzoom").count()) === 0, "this map has no reader camera");
    const home = await settledViewBox(page);

    // A wheel over the map with no focus in it and no modifier belongs to the page.
    // (hover scrolls a tall map into view first: a wheel off-screen reaches nothing.)
    await map.hover({ position: { x: 80, y: 60 } });
    await page.mouse.wheel(0, -300);
    await page.waitForTimeout(250);
    expect(await viewBox(page), "an unfocused wheel must not zoom the map").toBe(home);
    // With Ctrl held it zooms.
    await page.keyboard.down("Control");
    await page.mouse.wheel(0, -300);
    await page.keyboard.up("Control");
    await expect.poll(() => viewBox(page), { message: "Ctrl+wheel did not zoom" }).not.toBe(home);
    await page.getByRole("button", { name: "Reset" }).first().click();
    await expect.poll(() => viewBox(page), { message: "Reset did not return the default view box" }).toBe(home);

    // Keyboard: focus the diagram, plus zooms, an arrow pans, zero resets exactly.
    await map.focus();
    await page.keyboard.press("+");
    await expect.poll(() => viewBox(page)).not.toBe(home);
    const zoomed = await settledViewBox(page);
    await expect(page.locator(".tw-minimap").first(), "the overview appears once zoomed").toBeVisible();
    await page.keyboard.press("ArrowRight");
    await page.keyboard.press("ArrowDown");
    await expect.poll(() => viewBox(page), { message: "arrows did not pan" }).not.toBe(zoomed);
    await settledViewBox(page);
    await page.keyboard.press("0");
    await expect.poll(() => viewBox(page), { message: "0 did not return the default view box" }).toBe(home);
    expect(await settledViewBox(page)).toBe(home);
  });

  test("a tour takes the camera and the reader's view comes back when it ends", async ({ page }) => {
    test.skip(!tour, "no #tour route in smoke.json");
    await page.goto(base + route!.hash, { waitUntil: "load" });
    const map = page.locator(MAP).first();
    await expect(map).toBeVisible();
    test.skip((await page.locator(".tw-panzoom").count()) === 0, "this map has no reader camera");
    await map.focus();
    await page.keyboard.press("+");
    await page.keyboard.press("+");
    await page.keyboard.press("ArrowRight");
    const mine = await settledViewBox(page);

    // The tour: its camera, no reader controls, and the reader's keys do nothing.
    await page.evaluate(() => (window.location.hash = "#tour"));
    await expect(page.locator(".tour-caption").first()).toBeVisible();
    const tourMap = page.locator(MAP).first();
    await expect(tourMap).toBeVisible();
    await expect(page.locator(".tw-panzoom"), "no reader camera controls inside a tour").toHaveCount(0);
    const tourView = await settledViewBox(page);
    expect(tourView, "the tour did not take the camera").not.toBe(mine);
    await tourMap.focus();
    await page.keyboard.press("+");
    await page.waitForTimeout(400);
    expect(await settledViewBox(page), "the reader moved the camera during a tour").toBe(tourView);

    // Leave the tour: the reader's own view is back, exactly.
    await page.evaluate((h) => (window.location.hash = h || "#"), route!.hash);
    await expect(page.locator(route!.play!.watch).first()).toBeVisible();
    await expect.poll(() => viewBox(page), { message: "the reader's view was not restored" }).toBe(mine);
  });

  test("the legend lists exactly the kind families the map draws", async ({ page }) => {
    const anatomy = manifest.routes.find((r) => r.hash === "#anatomy");
    test.skip(!anatomy, "no #anatomy route in smoke.json");
    await page.goto(base + "#anatomy", { waitUntil: "load" });
    await expect(page.locator(MAP).first()).toBeVisible();
    test.skip((await page.locator(".tw-legend").count()) === 0, "this twin has not adopted the shared legend");
    const drawn = await page
      .locator(`${MAP} [data-map-region]`)
      .evaluateAll((els) => [...new Set(els.map((el) => el.getAttribute("data-family")))].sort());
    const listed = await page
      .locator(".tw-legend li[data-family]")
      .evaluateAll((els) => els.map((el) => el.getAttribute("data-family")).sort());
    expect(listed).toEqual(drawn);
  });
});
