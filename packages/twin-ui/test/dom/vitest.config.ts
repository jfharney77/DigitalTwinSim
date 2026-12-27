import { defineConfig } from "vitest/config";
import { fileURLToPath } from "node:url";

// The tests that need a DOM: the camera tween, the reduced-motion hook, the
// tour player and the static fetch shim's URLs. Pure logic stays under Node's
// own runner in ../*.test.ts (`npm run test:unit`, no install needed); this
// half is `npm run test:dom` and needs the root `npm ci`.
export default defineConfig({
  root: fileURLToPath(new URL("../..", import.meta.url)),
  // staticApi.ts reads its build flag as `(import.meta as ...).env`, which
  // Vite fills in when it transforms the file, so `vi.stubEnv` cannot reach
  // it. Every file in this run therefore sees a static build; the normal
  // build's behaviour is covered under Node in ../staticnaming.test.ts.
  define: { "import.meta.env.VITE_STATIC": JSON.stringify("1") },
  test: {
    include: ["test/dom/**/*.test.{ts,tsx}"],
    environment: "jsdom",
    environmentOptions: {
      // A sub-path, as on the hosted site: static URLs must resolve under it.
      jsdom: { url: "https://twins.test/site/DellPowerStore/" },
    },
    restoreMocks: true,
    unstubEnvs: true,
    unstubGlobals: true,
  },
});
