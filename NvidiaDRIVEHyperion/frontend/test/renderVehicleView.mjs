// Renders VehicleView to static SVG under Node: esbuild compiles the TSX, and
// @twinsim/twin-ui is replaced by a fixed stub so the snapshot covers this
// component's own drawing and not the shared map chrome.
import { build } from "esbuild";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));

const STUB = `
  const look = { fill: "#111", stroke: "#222", text: "#333" };
  export const kindStyles = (kinds) => Object.fromEntries(kinds.map((k) => [k, look]));
  export const kindActiveFills = (kinds) => Object.fromEntries(kinds.map((k) => [k, "#444"]));
  export const MapFrame = ({ children }) => children;
  export const usePanZoom = () => ({ camera: undefined });
  export const useAccessibleMap = () => ({ svgProps: {}, region: () => ({}) });
`;

export const fixture = (name) =>
  JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), "utf8"));

export async function loadRenderer() {
  const out = await build({
    stdin: {
      contents: `
        import { createElement } from "react";
        import { renderToStaticMarkup } from "react-dom/server";
        import { VehicleView } from "./src/components/VehicleView";
        export const render = (props) => renderToStaticMarkup(createElement(VehicleView, props));
      `,
      resolveDir: root,
      loader: "ts",
    },
    bundle: true,
    write: false,
    format: "cjs",
    platform: "node",
    jsx: "automatic",
    define: { "process.env.NODE_ENV": '"production"' },
    plugins: [
      {
        name: "stub-twin-ui",
        setup(b) {
          b.onResolve({ filter: /^@twinsim\/twin-ui$/ }, () => ({ path: "stub", namespace: "stub" }));
          b.onLoad({ filter: /.*/, namespace: "stub" }, () => ({ contents: STUB, loader: "js" }));
        },
      },
    ],
  });
  const module = { exports: {} };
  new Function("require", "module", "exports", out.outputFiles[0].text)(
    createRequire(import.meta.url),
    module,
    module.exports,
  );
  return module.exports.render;
}
