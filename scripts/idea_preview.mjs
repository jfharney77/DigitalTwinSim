#!/usr/bin/env node
// Draw every step of a one-idea twin's map to SVG files, and say what a reader
// would trip over: a line that runs through a block it does not belong to, a
// label with no room, a line label over a block.
//
//   node scripts/idea_preview.mjs DellPowerSwitchZ9864F --out /tmp/preview
//   node scripts/idea_preview.mjs --lint DellPowerSwitchZ9864F DellPowerPath
//
// It needs no browser and no npm install: the positions come from
// packages/twin-ui/src/components/ideatwin/layout.ts, the file the page itself
// uses (node 22.18 or newer reads TypeScript directly), and the data from the
// twin's own backend modules, imported by python3.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { CAPTION, MARGIN, TONES, layoutBar, layoutLines, layoutRegions } from "../packages/twin-ui/src/components/ideatwin/layout.ts";

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
const lintOnly = args.includes("--lint");
const at = args.indexOf("--out");
const out = at >= 0 ? args[at + 1] : "/tmp/idea-preview";
const names = args.filter((a, i) => !a.startsWith("--") && (at < 0 || i !== at + 1));
const palette = JSON.parse(readFileSync(join(REPO, "packages/twin-ui/src/components/legend/palette.json"), "utf8"));

const DUMP = `
import json, sys
sys.path[:0] = [sys.argv[1], sys.argv[2]]
from app.anatomy import ANATOMY
from app.engine import simulate
print(json.dumps({"anatomy": ANATOMY.model_dump(mode="json", by_alias=True), "trace": [s.model_dump(mode="json", by_alias=True) for s in simulate()]}))
`;

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
const text = (row, fill, bold) =>
  `<text x="${row.x}" y="${row.y}" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-size="${row.size}" fill="${fill}"${bold ? ' font-weight="bold"' : ""}>${esc(row.text)}</text>`;

/** A block's stacked bar, as IdeaMap.tsx draws it. */
function drawBar({ frame, parts, outlines, marks }) {
  const rect = (b, rest) => `<rect x="${b.x}" y="${b.y}" width="${b.w}" height="${b.h}" ${rest}/>`;
  const words = (rows, fill) => rows.map((row) => text(row, fill)).join("");
  return [
    rect(frame, 'fill="#0d1420" stroke="#33425a" stroke-width="0.2"'),
    ...parts.map((b) => rect(b, `fill="${TONES[b.tone].gauge}" stroke="${TONES[b.tone].stroke}" stroke-width="0.2"`) + words(b.label, "#ffffff")),
    ...outlines.map((b) => rect(b, 'fill="#0d1420" fill-opacity="0.75" stroke="#ffffff" stroke-width="0.3" stroke-dasharray="0.9 0.6"') + words(b.label, "#ffffff")),
    ...marks.map((m) => `<line x1="${m.x}" x2="${m.x + m.w}" y1="${m.y}" y2="${m.y}" stroke="#ffffff" stroke-width="0.45"/>` + words(m.label, "#dbe4f0")),
  ].join("\n");
}

export function drawStep(anatomy, state) {
  const W = anatomy.width + 2 * MARGIN;
  const H = anatomy.height + 2 * MARGIN;
  const active = new Set(state.activeRegions);
  const bars = Object.fromEntries((state.bars ?? []).map((b) => [b.regionId, b]));
  const parts = [`<rect x="0" y="0" width="${W}" height="${H + CAPTION}" fill="#0a0e14"/>`,
    `<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="1.5" fill="#0d1420" stroke="#1f2935" stroke-width="0.6"/>`,
    `<g transform="translate(${MARGIN} ${MARGIN})">`];
  for (const { region: r, look, holds, label, reading, gauge, cells } of layoutRegions(anatomy, state.looks, new Set(Object.keys(bars)))) {
    const c = palette.families[palette.kinds[r.kind] ?? "other"];
    const tone = look ? TONES[look.tone] : null;
    const dark = look?.tone === "off";
    const on = active.has(r.id);
    const box = `x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" rx="0.8"`;
    parts.push(`<rect ${box} fill="${dark ? "#10161f" : holds ? "#111a28" : on ? c.activeFill : c.fill}"/>`);
    if (gauge) parts.push(`<rect x="${gauge.x}" y="${gauge.y}" width="${gauge.w}" height="${gauge.h}" rx="0.8" fill="${(tone ?? TONES.on).gauge}"/>`);
    parts.push(`<rect ${box} fill="none" stroke="${tone ? tone.stroke : on ? "#ffd23f" : c.stroke}" stroke-width="${on || tone ? 0.45 : 0.22}"${dark ? ' stroke-dasharray="1.1 0.8"' : ""}/>`);
    for (const k of cells)
      parts.push(`<rect x="${k.x}" y="${k.y}" width="${k.w}" height="${k.h}" fill="${k.tone === null ? "#1c2736" : k.tone === "off" ? "#0d1420" : TONES[k.tone].stroke}" stroke="${k.tone === null ? "#33425a" : TONES[k.tone].stroke}" stroke-width="0.12"/>`);
    if (bars[r.id]) parts.push(drawBar(layoutBar(r, bars[r.id])));
    for (const row of label) parts.push(text(row, dark ? TONES.off.text : on ? "#ffffff" : c.text));
    for (const row of reading) parts.push(text(row, tone?.text ?? "#ffffff", true));
  }
  for (const { line, points, width, head, label } of layoutLines(anatomy, state.lines)) {
    const t = TONES[line.tone];
    parts.push(`<path d="${points.map(([x, y], i) => `${i ? "L" : "M"} ${x} ${y}`).join(" ")}" fill="none" stroke="${t.stroke}" stroke-width="${width}" stroke-opacity="${line.moving ? 0.6 : 0.3}"${line.moving ? "" : ' stroke-dasharray="0.8 1"'}/>`);
    if (line.moving) parts.push(`<polygon points="${head.map((p) => p.join(",")).join(" ")}" fill="${t.stroke}"/>`);
    if (label) parts.push(text(label, t.text));
  }
  parts.push("</g>",
    `<text x="${MARGIN}" y="${H + 2.6}" font-family="Helvetica, Arial, sans-serif" font-size="1.7" fill="#8494aa">${esc(anatomy.leftCaption)}</text>`,
    `<text x="${W - MARGIN}" y="${H + 2.6}" text-anchor="end" font-family="Helvetica, Arial, sans-serif" font-size="1.7" fill="#8494aa">${esc(anatomy.rightCaption)}</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H + CAPTION}" width="${W * 12}" height="${(H + CAPTION) * 12}">${parts.join("\n")}</svg>\n`;
}

const cuts = (r, x0, y0, x1, y1, slack = 0.15) =>
  Math.max(x0, x1) > r.x + slack && Math.min(x0, x1) < r.x + r.w - slack && Math.max(y0, y1) > r.y + slack && Math.min(y0, y1) < r.y + r.h - slack;

/** What a reader would trip over on one step. */
export function lintStep(anatomy, state) {
  const found = [];
  const where = `step ${state.step} (${state.label})`;
  const blocks = layoutRegions(anatomy, state.looks);
  for (const b of blocks) {
    if (b.label.length === 0) found.push(`${where}: ${b.region.id} has no room for its label`);
    if (b.look?.text && b.reading.length === 0) found.push(`${where}: ${b.region.id} has no room for "${b.look.text}"`);
  }
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  for (const { line, points, label } of layoutLines(anatomy, state.lines)) {
    const ends = new Set([line.source, line.target]);
    for (const e of [...ends]) {
      if (byId.get(e).parent) ends.add(byId.get(e).parent);
      for (const r of anatomy.regions) if (r.parent === e) ends.add(r.id);
    }
    for (const r of anatomy.regions) {
      if (ends.has(r.id)) continue;
      if (points.slice(1).some(([x, y], i) => cuts(r, points[i][0], points[i][1], x, y))) found.push(`${where}: the line ${line.source} to ${line.target} runs through ${r.id}`);
    }
    if (line.label && !label) found.push(`${where}: no room for the line label "${line.label}"`);
    if (label) {
      const half = (label.text.length * 0.56 * label.size) / 2;
      for (const r of anatomy.regions) {
        const holds = anatomy.regions.some((q) => q.parent === r.id);
        if (!holds && cuts(r, label.x - half, label.y - label.size * 0.8, label.x + half, label.y, 0.05)) found.push(`${where}: the line label "${line.label}" lies over ${r.id}`);
      }
      if (label.x - half < 0 || label.x + half > anatomy.width) found.push(`${where}: the line label "${line.label}" runs off the map`);
    }
  }
  return found;
}

let bad = 0;
for (const name of names) {
  const data = JSON.parse(execFileSync("python3", ["-c", DUMP, join(REPO, name, "backend"), REPO], { encoding: "utf8", maxBuffer: 1 << 26 }));
  const found = data.trace.flatMap((s) => lintStep(data.anatomy, s));
  for (const f of found) console.log(`${name}: ${f}`);
  bad += found.length;
  if (!lintOnly) {
    mkdirSync(join(out, name), { recursive: true });
    for (const s of data.trace) writeFileSync(join(out, name, `step-${String(s.step).padStart(2, "0")}.svg`), drawStep(data.anatomy, s));
    console.log(`${name}: ${data.trace.length} steps drawn in ${join(out, name)}`);
  }
}
if (bad) process.exitCode = 1;
