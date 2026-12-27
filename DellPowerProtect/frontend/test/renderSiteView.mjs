// Renders SiteView to static SVG markup under node, for the snapshot test.
// esbuild (already here for Vite) bundles the component with React's server
// renderer; stylesheets are dropped, since markup is all that is compared.
import { build } from "esbuild";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

export async function loadRenderer() {
  const result = await build({
    stdin: {
      contents: `
        import { createElement } from "react";
        import { renderToStaticMarkup } from "react-dom/server";
        import { SiteView } from "./src/components/SiteView.tsx";
        export const render = (props) =>
          renderToStaticMarkup(createElement(SiteView, props));
      `,
      resolveDir: resolve(here, ".."),
      loader: "js",
    },
    bundle: true,
    write: false,
    format: "esm",
    platform: "node",
    jsx: "automatic",
    loader: { ".css": "empty", ".svg": "empty" },
    alias: { "@twinsim/twin-ui": resolve(here, "../../../packages/twin-ui/src/index.ts") },
    banner: {
      js: 'import { createRequire as __cr } from "node:module"; const require = __cr(import.meta.url);',
    },
    logLevel: "silent",
  });
  const dir = await mkdtemp(join(tmpdir(), "siteview-"));
  const file = join(dir, "siteview.mjs");
  await writeFile(file, result.outputFiles[0].text);
  try {
    return (await import(pathToFileURL(file).href)).render;
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
}
