import { defineConfig, chromium } from "@playwright/test";
import { existsSync } from "node:fs";

// Browser smoke tests for one component at a time. scripts/smoke.sh starts the
// component's backend + frontend and sets COMPONENT and BASE_URL; running this
// config directly works too if both servers are already up:
//   COMPONENT=GPU BASE_URL=http://localhost:5173 npx playwright test -c e2e
//
// The pinned @playwright/test (1.63.0) matches the cached chromium-1243 build in
// ~/.cache/ms-playwright. If that build is missing (a fresh machine that never
// ran `npx playwright install chromium`), fall back to the system Chrome.
function launchOptions() {
  const forced = process.env.SMOKE_CHROME;
  if (forced) return { executablePath: forced };
  let bundled = "";
  try {
    bundled = chromium.executablePath();
  } catch {
    bundled = "";
  }
  if (bundled && existsSync(bundled)) return {};
  if (existsSync("/usr/bin/google-chrome")) return { executablePath: "/usr/bin/google-chrome" };
  return {};
}

// Playwright empties outputDir when a run starts. One shared directory meant
// concurrent runs (several components smoke-tested at once) deleted each
// other's in-flight trace files, and passing tests failed at
// browserContext.close with ENOENT. Each component now gets its own directory;
// SMOKE_OUTPUT overrides it (smoke.sh passes its per-component path).
const outputDir =
  process.env.SMOKE_OUTPUT ?? `test-results/${process.env.COMPONENT ?? "unnamed"}`;

// SMOKE_TRACE=off|on|retain-on-failure (default) — traces are written only on
// failure, but an operator can switch them off entirely.
type TraceMode = "off" | "on" | "retain-on-failure" | "on-first-retry";
const trace = (process.env.SMOKE_TRACE as TraceMode | undefined) ?? "retain-on-failure";

// Two viewports, one at a time. `desktop` (1440x900) is the default; `mobile`
// is a 390x844 touch phone (future_enhancements/20) and is opt-in:
// SMOKE_VIEWPORT=mobile, which `scripts/smoke.sh <Component> --mobile` and
// `scripts/smoke_static.sh --mobile` set. On the mobile project the spec also
// fails a route that scrolls sideways and taps, rather than clicks, the
// playback control. Only the selected project is defined, so a bare
// `playwright test -c e2e` still runs each route once.
const mobile = process.env.SMOKE_VIEWPORT === "mobile";
const project = mobile
  ? {
      name: "mobile",
      use: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 },
    }
  : { name: "desktop", use: { viewport: { width: 1440, height: 900 } } };

export default defineConfig({
  testDir: ".",
  // SMOKE_SPEC=keyboard.spec.ts (scripts/smoke.sh <Component> --keyboard) runs the keyboard-only spec instead.
  testMatch: process.env.SMOKE_SPEC ?? "smoke.spec.ts",
  outputDir,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  reporter: [["list"]],
  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost:5173",
    launchOptions: launchOptions(),
    trace,
  },
  projects: [project],
});
