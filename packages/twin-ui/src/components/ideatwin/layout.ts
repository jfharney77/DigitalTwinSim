// Where everything on a one-idea map goes: pure arithmetic, so it runs under
// node --test and in scripts/idea_preview.mjs with no browser and no React.
// The text fit is the same arithmetic as twinkit/oneidea_checks.py, which
// refuses a label that would not fit; both are held to
// twinkit/tests/idea_text_fit.json.
import type { IdeaAnatomy, IdeaBar, IdeaLine, IdeaLook, IdeaRegion, Tone } from "./types";

export const GLYPH = 0.56;
export const LINE = 1.18;
export const MAX_LABEL = 1.9;
export const MIN_LABEL = 1.25;
export const MAX_READING = 2.6;
export const MIN_READING = 1.3;
/** Height of the label strip over a grid or over inner blocks. */
export const STRIP = 2.6;
/** Height of the reading strip under a grid. */
export const GRID_READING = 2.8;

/** The map's outline padding, in map units. */
export const MARGIN = 2.5;
/** Room under the outline for the end captions. */
export const CAPTION = 4;

/** Diagram colours, dark in both page themes like every map in this repo. */
export const TONES: Record<Tone, { stroke: string; text: string; gauge: string }> = {
  on: { stroke: "#ffd23f", text: "#ffe27a", gauge: "#6b5a1c" },
  second: { stroke: "#7cc4ff", text: "#b9e0ff", gauge: "#234a69" },
  good: { stroke: "#6fdc8c", text: "#b4f0c4", gauge: "#235a36" },
  warn: { stroke: "#ff8a4c", text: "#ffc3a1", gauge: "#6e3216" },
  off: { stroke: "#727a84", text: "#a9b1bb", gauge: "#2a313b" },
};

/**
 * The second sign of each tone, so none rests on colour alone: a glyph drawn in
 * a box of 10 by 10, and the dash of a moving line (each repeats every 3 units,
 * which is what the shared flow animation needs). "off" has a dashed edge.
 */
export const SIGNS: Record<Tone, { glyph: string; filled: boolean; dash: string }> = {
  on: { glyph: "M5 2.4 A2.6 2.6 0 1 1 4.99 2.4 Z", filled: true, dash: "1.2 1.8" },
  second: { glyph: "M5 1.2 L8.8 5 L5 8.8 L1.2 5 Z M5 3.6 L3.6 5 L5 6.4 L6.4 5 Z", filled: true, dash: "2.2 0.8" },
  good: { glyph: "M1.8 5.4 L4.2 7.8 L8.4 2.6", filled: false, dash: "0.5 1" },
  warn: { glyph: "M5 1 L9.2 8.6 L0.8 8.6 Z", filled: true, dash: "1.2 0.5 0.5 0.8" },
  off: { glyph: "", filled: false, dash: "" },
};

/** Dark marks over the coloured cells of a grid, one path per tone; yellow cells stay plain. */
export function cellMarks(cells: RegionLayout["cells"]): string {
  const n = (v: number) => Math.round(v * 1000) / 1000;
  return cells
    .map(({ x, y, w, h, tone }) => {
      if (tone === "second") return `M${n(x + w * 0.2)} ${n(y + h / 2)}h${n(w * 0.6)}`;
      if (tone === "warn") return `M${n(x + w * 0.2)} ${n(y + h * 0.8)}L${n(x + w * 0.8)} ${n(y + h * 0.2)}`;
      if (tone === "good") return `M${n(x + w * 0.5)} ${n(y + h / 2)}h0.001`;
      return "";
    })
    .join("");
}

export interface Fitted {
  size: number;
  rows: string[];
}

/** `text` broken at spaces into at most `lines` lines, the longest as short as can be. */
export function wrap(text: string, lines: number): string[] {
  const words = text.split(" ");
  if (lines <= 1 || words.length === 1) return [text];
  const longest = (rows: string[]) => Math.max(...rows.map((r) => r.length));
  let best = [text];
  for (let cut = 1; cut < words.length; cut++) {
    const made = [words.slice(0, cut).join(" "), ...wrap(words.slice(cut).join(" "), lines - 1)];
    if (longest(made) < longest(best)) best = made;
  }
  return best;
}

/** The largest size at which `text` fits in `w` by `h`, and its lines; null if none does. */
export function fit(text: string, w: number, h: number, biggest: number, smallest: number, maxLines = 3): Fitted | null {
  let best: Fitted | null = null;
  for (let n = 1; n <= maxLines; n++) {
    const rows = wrap(text, n);
    const size = Math.min(biggest, w / (Math.max(...rows.map((r) => r.length)) * GLYPH), h / (rows.length * LINE));
    if (size >= smallest && (best === null || size > best.size + 0.05)) best = { size, rows };
  }
  return best;
}

export interface TextRow {
  x: number;
  y: number;
  size: number;
  text: string;
}

function centred(f: Fitted | null, cx: number, top: number, height: number): TextRow[] {
  if (!f) return [];
  const step = f.size * LINE;
  const first = top + (height - step * f.rows.length) / 2 + f.size * 0.86;
  return f.rows.map((text, i) => ({ x: cx, y: first + i * step, size: f.size, text }));
}

export interface RegionLayout {
  region: IdeaRegion;
  look: IdeaLook | null;
  holds: boolean;
  label: TextRow[];
  reading: TextRow[];
  /** The filled part of the block's gauge. */
  gauge: { x: number; y: number; w: number; h: number } | null;
  /** The block's grid, one entry per cell, in reading order; tone null at rest. */
  cells: { x: number; y: number; w: number; h: number; tone: Tone | null }[];
}

function layoutCells(r: IdeaRegion, look: IdeaLook | null): RegionLayout["cells"] {
  const [cols, rows] = r.grid;
  if (!cols || !rows) return [];
  const tones = (look?.cells ?? []).flatMap((run) => Array<Tone>(run.count).fill(run.tone));
  const w = (r.w - 1.2) / cols;
  const h = (r.h - 0.9 - STRIP - (look?.text ? GRID_READING : 0)) / rows;
  // A sliver between cells, thinner where there are many.
  const gap = Math.min(0.35, w * 0.18, h * 0.18);
  return Array.from({ length: cols * rows }, (_, i) => ({
    x: r.x + 0.6 + (i % cols) * w + gap / 2,
    y: r.y + 0.3 + STRIP + Math.floor(i / cols) * h + gap / 2,
    w: w - gap,
    h: h - gap,
    tone: tones[i] ?? null,
  }));
}

/** Every block of a step: its label, its reading and its gauge, in map units. */
export function layoutRegions(anatomy: IdeaAnatomy, looks: readonly IdeaLook[], barred: ReadonlySet<string> = new Set()): RegionLayout[] {
  const parents = new Set(anatomy.regions.map((r) => r.parent).filter(Boolean));
  const byId = new Map(looks.map((k) => [k.regionId, k]));
  // Outer blocks first, so what they hold is drawn over them.
  const ordered = [...anatomy.regions].sort((a, b) => Number(!!a.parent) - Number(!!b.parent));
  return ordered.map((region) => {
    const look = byId.get(region.id) ?? null;
    const holds = parents.has(region.id);
    const cx = region.x + region.w / 2;
    const w = region.w - 1.2;
    const inner = region.h - 1.0;
    const text = holds ? "" : (look?.text ?? "");
    const cells = layoutCells(region, look);
    const label = holds || cells.length || barred.has(region.id)
      ? centred(fit(region.label, w, STRIP, MAX_LABEL, MIN_LABEL), cx, region.y + 0.3, STRIP)
      : text
        ? centred(fit(region.label, w, inner * 0.46, MAX_LABEL, MIN_LABEL), cx, region.y + 0.5, inner * 0.46)
        : centred(fit(region.label, w, inner, MAX_LABEL, MIN_LABEL), cx, region.y + 0.5, inner);
    const reading = text
      ? cells.length
        ? centred(fit(text, w, GRID_READING, MAX_READING, MIN_READING), cx, region.y + region.h - 0.3 - GRID_READING, GRID_READING)
        : centred(fit(text, w, inner * 0.5, MAX_READING, MIN_READING), cx, region.y + 0.5 + inner * 0.5, inner * 0.5)
      : [];
    const fill = look?.fill;
    const gauge =
      fill === null || fill === undefined || region.gauge === "none" || fill <= 0
        ? null
        : region.gauge === "up"
          ? { x: region.x, y: region.y + region.h * (1 - fill), w: region.w, h: region.h * fill }
          : { x: region.x, y: region.y, w: region.w * fill, h: region.h };
    return { region, look, holds, label, reading, gauge, cells };
  });
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface BarLayout {
  regionId: string;
  frame: Box;
  parts: (Box & { tone: Tone; label: TextRow[] })[];
  marks: { x: number; y: number; w: number; label: TextRow[] }[];
  outlines: (Box & { label: TextRow[] })[];
}

/** A block's bar: the parts stacked from the foot, limits across it with their names beside it. */
export function layoutBar(r: IdeaRegion, bar: IdeaBar): BarLayout {
  const room = r.w - 1.6;
  const frame = { x: r.x + 0.8, y: r.y + STRIP + 0.9, w: room * 0.6, h: r.h - STRIP - 1.7 };
  const beside = room * 0.4 - 0.5;
  const box = (from: number, share: number): Box => ({ x: frame.x, y: frame.y + frame.h * (1 - from - share), w: frame.w, h: frame.h * share });
  const inside = (b: Box, text: string) => (text ? centred(fit(text, b.w - 0.4, b.h, 1.5, 1.05, 2), b.x + b.w / 2, b.y, b.h) : []);
  let from = 0;
  const parts = bar.parts.map((p) => {
    const b = box(from, p.share);
    from += p.share;
    return { ...b, tone: p.tone, label: inside(b, p.label) };
  });
  const marks = bar.marks.map((m) => {
    const y = frame.y + frame.h * (1 - m.at);
    return {
      x: frame.x,
      y,
      w: frame.w + 0.5,
      label: centred(fit(m.label, beside, 3.2, 1.35, 1.05, 2), frame.x + frame.w + 0.5 + beside / 2, y - 1.6, 3.2),
    };
  });
  const outlines = bar.outlines.map((o) => {
    const b = box(o.start, o.share);
    return { ...b, label: inside(b, o.label) };
  });
  return { regionId: r.id, frame, parts, marks, outlines };
}

export interface LineLayout {
  line: IdeaLine;
  /** Orthogonal path from one block's edge to the other's. */
  points: [number, number][];
  width: number;
  /** The arrowhead at the target's edge. */
  head: [number, number][];
  label: TextRow | null;
}

type Side = "left" | "right" | "top" | "bottom";

function sides(a: IdeaRegion, b: IdeaRegion): [Side, Side] {
  const gapX = Math.max(b.x - (a.x + a.w), a.x - (b.x + b.w));
  const gapY = Math.max(b.y - (a.y + a.h), a.y - (b.y + b.h));
  if (gapX >= gapY) return b.x >= a.x + a.w ? ["right", "left"] : ["left", "right"];
  return b.y >= a.y + a.h ? ["bottom", "top"] : ["top", "bottom"];
}

/**
 * The lines of a step. Lines that leave or enter one side of a block share it
 * out evenly, in the order of where they are going, so they do not cross at
 * the edge. A line whose two ends overlap across the gap is drawn straight.
 */
export function layoutLines(anatomy: IdeaAnatomy, lines: readonly IdeaLine[]): LineLayout[] {
  const byId = new Map(anatomy.regions.map((r) => [r.id, r]));
  const known = lines.filter((n) => byId.has(n.source) && byId.has(n.target));
  type End = { line: number; other: number; region: IdeaRegion; side: Side };
  const ends = new Map<string, End[]>();
  const pairs = known.map((n, i) => {
    const a = byId.get(n.source)!;
    const b = byId.get(n.target)!;
    const [sa, sb] = sides(a, b);
    const across = sa === "left" || sa === "right";
    const mid = (r: IdeaRegion) => (across ? r.y + r.h / 2 : r.x + r.w / 2);
    const put = (r: IdeaRegion, side: Side, other: IdeaRegion) => {
      const key = `${r.id}:${side}`;
      ends.set(key, [...(ends.get(key) ?? []), { line: i, other: mid(other), region: r, side }]);
    };
    put(a, sa, b);
    put(b, sb, a);
    return { a, b, sa, sb, across };
  });
  const at = (r: IdeaRegion, side: Side, i: number): number => {
    const all = [...ends.get(`${r.id}:${side}`)!].sort((p, q) => p.other - q.other || p.line - q.line);
    const k = all.findIndex((e) => e.line === i);
    const [from, size] = side === "left" || side === "right" ? [r.y, r.h] : [r.x, r.w];
    return from + (size * (k + 1)) / (all.length + 1);
  };
  return known.map((line, i) => {
    const { a, b, sa, sb, across } = pairs[i];
    let p = at(a, sa, i);
    let q = at(b, sb, i);
    // Straight where the two sides face each other and each carries one line.
    const [a0, a1, b0, b1] = across ? [a.y, a.y + a.h, b.y, b.y + b.h] : [a.x, a.x + a.w, b.x, b.x + b.w];
    const alone = (r: IdeaRegion, s: Side) => ends.get(`${r.id}:${s}`)!.length === 1;
    const inA = (v: number) => v >= a0 + 0.6 && v <= a1 - 0.6;
    const inB = (v: number) => v >= b0 + 0.6 && v <= b1 - 0.6;
    if (alone(a, sa) && inA(q)) p = q;
    else if (alone(b, sb) && inB(p)) q = p;
    const edge = (r: IdeaRegion, s: Side) => (s === "left" ? r.x : s === "right" ? r.x + r.w : s === "top" ? r.y : r.y + r.h);
    const width = 0.3 + 1.3 * line.weight;
    const reach = 0.8 + width * 0.7;
    const from = edge(a, sa);
    const to = edge(b, sb);
    const dir = Math.sign(to - from) || 1;
    const stop = to - dir * reach;
    const middle = (from + stop) / 2;
    const flat: [number, number][] = p === q ? [[from, p], [stop, q]] : [[from, p], [middle, p], [middle, q], [stop, q]];
    const half = 0.55 + width * 0.55;
    const tip: [number, number][] = [[to, q], [stop, q - half], [stop, q + half]];
    const turn = (pts: [number, number][]): [number, number][] => (across ? pts : pts.map(([u, v]) => [v, u]));
    const gap = Math.abs(to - from);
    let label: TextRow | null = null;
    if (line.label) {
      // Over the line where it runs across; beside it where it runs down.
      const size = across ? Math.min(1.6, (gap - 0.6) / (line.label.length * GLYPH)) : 1.6;
      if (size >= 1.05) {
        label = across
          ? { x: (from + to) / 2, y: Math.min(p, q) - width / 2 - 0.45, size, text: line.label }
          : { x: Math.max(p, q) + width / 2 + 0.6 + (line.label.length * GLYPH * size) / 2, y: (from + to) / 2 + size * 0.35, size, text: line.label };
      }
    }
    return { line, points: turn(flat), width, head: turn(tip), label };
  });
}
