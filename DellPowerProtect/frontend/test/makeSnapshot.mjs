// Rewrites test/fixtures/siteview_plain.svg from the current SiteView.
// Run only when the plain (no trace props) drawing is meant to change.
import { readFile, writeFile } from "node:fs/promises";
import { loadRenderer } from "./renderSiteView.mjs";

const anatomy = JSON.parse(await readFile(new URL("./fixtures/anatomy.json", import.meta.url), "utf8"));
const render = await loadRenderer();
const svg = render({ anatomy, active: new Set(["dd-prod", "gap", "dd-vault"]), selected: "gap" });
await writeFile(new URL("./fixtures/siteview_plain.svg", import.meta.url), svg);
console.log(`wrote ${svg.length} bytes`);
