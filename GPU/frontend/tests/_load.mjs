// Shared by the node tests: compile src/*.ts modules on the fly with the
// TypeScript already installed (the fetchCounts.test.mjs pattern), and read
// the engine's fixture traces (DCI-390) back into state objects.
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ts = require("typescript");

// Compile the named modules into one temp directory so they can import each
// other, and return the last one's exports.
export async function loadModules(...names) {
  const dir = mkdtempSync(join(tmpdir(), "gpu-src-"));
  for (const name of names) {
    const src = readFileSync(join(here, "..", "src", `${name}.ts`), "utf8");
    const js = ts
      .transpileModule(src, { compilerOptions: { module: "ESNext", target: "ES2020" } })
      .outputText.replace(/from "\.\/([A-Za-z]+)"/g, 'from "./$1.mjs"');
    writeFileSync(join(dir, `${name}.mjs`), js);
  }
  return import(pathToFileURL(join(dir, `${names[names.length - 1]}.mjs`)).href);
}

// Engine traces written by backend/scripts/dump_fixture_traces.py.
export function loadFixtures() {
  const doc = JSON.parse(readFileSync(join(here, "fixtures", "traces.json"), "utf8"));
  return doc.fixtures.map((f) => ({
    ...f,
    trace: f.states.map((row) =>
      Object.fromEntries(doc.columns.map((c, i) => [c, row[i]])),
    ),
  }));
}
