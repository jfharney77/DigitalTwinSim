import type { Page } from "@playwright/test";

// DCI-035: the contrast of every SVG label against the shapes painted under it.
//
// axe's color-contrast rule judges text against CSS backgrounds. For an SVG
// <text> over a <rect> it cannot find one, so it files the node under
// `incomplete` ("background color could not be determined because it is
// overlapped by another element") and the smoke spec, which reads only
// `violations`, never sees it. This module fills that gap.
//
// The maths is here once, pure (WCAG 2 relative luminance from linearised
// sRGB, ratio (L1 + 0.05) / (L2 + 0.05)); the same formula and test vectors
// are in e2e/check_diagram_contrast.py. The browser side (collectSvgText)
// only reports colours: for each label, its fill and the stack of fills under
// its centre in paint order. Compositing and the verdict happen in Node.

export type RGBA = [number, number, number, number];

/** Parse a CSS colour as computed styles report it: rgb(), rgba(), #hex, `none`. */
export function parseColor(s: string | null | undefined): RGBA | null {
  if (!s) return null;
  const t = s.trim().toLowerCase();
  if (t === "none" || t === "transparent" || t === "") return t === "transparent" ? [0, 0, 0, 0] : null;
  let m = /^#([0-9a-f]{3,8})$/.exec(t);
  if (m) {
    let h = m[1];
    if (h.length === 3 || h.length === 4) h = h.split("").map((c) => c + c).join("");
    if (h.length !== 6 && h.length !== 8) return null;
    const n = (i: number) => parseInt(h.slice(i, i + 2), 16);
    return [n(0), n(2), n(4), h.length === 8 ? n(6) / 255 : 1];
  }
  m = /^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/.exec(t);
  if (m) {
    let a = 1;
    if (m[4] !== undefined) a = m[4].endsWith("%") ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
    return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), a];
  }
  m = /^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)$/.exec(t);
  if (m) {
    return [parseFloat(m[1]) * 255, parseFloat(m[2]) * 255, parseFloat(m[3]) * 255, m[4] ? parseFloat(m[4]) : 1];
  }
  return null;
}

/** WCAG 2 relative luminance of an opaque sRGB colour (0..255 channels). */
export function luminance([r, g, b]: [number, number, number] | RGBA): number {
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

/** WCAG 2 contrast ratio between two opaque colours, 1 to 21. */
export function contrastRatio(a: [number, number, number] | RGBA, b: [number, number, number] | RGBA): number {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

export function hexContrast(a: string, b: string): number {
  return contrastRatio(parseColor(a)!, parseColor(b)!);
}

/** Paint `top` (alpha in [3]) over an opaque `under`; source-over in sRGB, as browsers do. */
export function over(top: RGBA, under: RGBA): RGBA {
  const a = top[3];
  return [0, 1, 2].map((i) => a * top[i] + (1 - a) * under[i]).concat(1) as RGBA;
}

export function hex([r, g, b]: RGBA | [number, number, number]): string {
  return "#" + [r, g, b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
}

/** WCAG large text: 18 pt (24 px), or 14 pt (18.66 px) bold. */
export function isLargeText(px: number, weight: number): boolean {
  return px >= 24 || (weight >= 700 && px >= 18.66);
}

// --- What the browser reports ---------------------------------------------

export type Layer = { color: string; alpha: number; kind: string };
export type RawLabel = {
  where: string;
  text: string;
  fill: string;
  alpha: number;
  /** Opacity of the label's ancestors alone (a tour fading a whole layer). */
  groupOpacity: number;
  fontPx: number;
  weight: number;
  /** Bottom first: page background(s), then every SVG shape under the label's centre. */
  layers: Layer[];
  /** A halo stroke painted under the glyphs (paint-order: stroke). */
  halo: Layer | null;
  /** Something under the label has no single colour: a gradient, a pattern, an image. */
  byEye: string | null;
};

/**
 * Runs in the page. For every visible SVG <text> with content: its computed
 * fill and opacity, and every filled shape of the same root <svg> that is
 * painted before it (document order is SVG paint order) and contains the
 * label's centre. Containment is SVGGeometryElement.isPointInFill, not
 * document.elementsFromPoint: hit-testing skips shapes with
 * `pointer-events: none`, which many diagrams set on their decoration.
 */
export function collectSvgText(): RawLabel[] {
  const SKIP = "defs, clipPath, mask, symbol, marker, pattern, title, desc, foreignObject";
  const SHAPES = "rect, circle, ellipse, path, polygon, polyline, image";
  const visible = (el: Element) =>
    typeof (el as any).checkVisibility === "function"
      ? (el as any).checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })
      : getComputedStyle(el).visibility !== "hidden";
  const opacityChain = (el: Element) => {
    let a = 1;
    for (let p: Element | null = el; p; p = p.parentElement) a *= parseFloat(getComputedStyle(p).opacity || "1");
    return a;
  };
  const rootSvg = (el: Element): SVGSVGElement | null => {
    let s = (el as SVGElement).ownerSVGElement;
    while (s && s.ownerSVGElement) s = s.ownerSVGElement;
    return s;
  };
  const describe = (el: Element): string => {
    const part = (e: Element) => {
      let s = e.tagName.toLowerCase();
      if (e.id) return `${s}#${e.id}`;
      const cls = e.getAttribute("class");
      if (cls) s += "." + cls.trim().split(/\s+/).slice(0, 2).join(".");
      return s;
    };
    const chain: string[] = [];
    for (let p: Element | null = el; p && chain.length < 4; p = p.parentElement) {
      chain.unshift(part(p));
      if (p.tagName.toLowerCase() === "svg" && !(p as SVGElement).ownerSVGElement) break;
    }
    return chain.join(" > ");
  };
  // The colour behind the root <svg>: its own background, then its ancestors'.
  const pageLayers = (el: Element): Layer[] => {
    const out: Layer[] = [];
    for (let p: Element | null = el; p; p = p.parentElement) {
      const cs = getComputedStyle(p);
      if (cs.backgroundImage && cs.backgroundImage !== "none") {
        out.unshift({ color: cs.backgroundColor, alpha: 1, kind: "css-image" });
      }
      const bg = cs.backgroundColor;
      if (bg && bg !== "transparent" && !/rgba\([^)]*,\s*0\)$/.test(bg)) {
        out.unshift({ color: bg, alpha: 1, kind: p.tagName.toLowerCase() });
        // An opaque background ends the walk; a translucent one keeps going.
        if (!/rgba/.test(bg) || /,\s*1\)$/.test(bg)) return out;
      }
    }
    out.unshift({ color: "rgb(255, 255, 255)", alpha: 1, kind: "canvas" });
    return out;
  };

  type Shape = { el: SVGGeometryElement | SVGImageElement; box: DOMRect; layer: Layer; byEye: string | null };
  const shapesOf = new Map<SVGSVGElement, Shape[]>();
  const shapes = (svg: SVGSVGElement): Shape[] => {
    let list = shapesOf.get(svg);
    if (list) return list;
    list = [];
    for (const el of Array.from(svg.querySelectorAll(SHAPES))) {
      if (el.closest(SKIP)) continue;
      if (!visible(el)) continue;
      const box = el.getBoundingClientRect();
      if (box.width < 1 || box.height < 1) continue;
      const cs = getComputedStyle(el);
      const alpha = opacityChain(el);
      if (alpha <= 0.001) continue;
      if (el.tagName.toLowerCase() === "image") {
        list.push({ el: el as SVGImageElement, box, layer: { color: "", alpha, kind: "image" }, byEye: "an <image> under the label" });
        continue;
      }
      const fill = cs.fill;
      if (!fill || fill === "none") continue;
      const fo = parseFloat(cs.fillOpacity || "1");
      if (fo * alpha <= 0.001) continue;
      if (/^url\(/.test(fill)) {
        list.push({ el: el as SVGGeometryElement, box, layer: { color: "", alpha: fo * alpha, kind: el.tagName.toLowerCase() },
                    byEye: `a gradient or pattern fill (${fill.replace(/^url\(["']?[^#]*/, "url(").replace(/["']/g, "").slice(0, 40)})` });
        continue;
      }
      if (/^rgba?\(\s*\d+[,\s]+\d+[,\s]+\d+[,\s/]+0\s*\)$/.test(fill)) continue;
      list.push({ el: el as SVGGeometryElement, box, layer: { color: fill, alpha: fo * alpha, kind: el.tagName.toLowerCase() }, byEye: null });
    }
    shapesOf.set(svg, list);
    return list;
  };
  const contains = (s: Shape, x: number, y: number): boolean => {
    if (x < s.box.left || x > s.box.right || y < s.box.top || y > s.box.bottom) return false;
    if (s.layer.kind === "image" || typeof (s.el as any).isPointInFill !== "function") return true;
    const ctm = (s.el as SVGGraphicsElement).getScreenCTM();
    if (!ctm) return false;
    const pt = new DOMPoint(x, y).matrixTransform(ctm.inverse());
    try {
      return (s.el as SVGGeometryElement).isPointInFill(pt);
    } catch {
      return true;
    }
  };

  // A run of glyphs is a <text> or <tspan>'s own text nodes: a <text> whose
  // words all sit in <tspan>s with their own fills is judged by those fills.
  const ownText = (el: Element) =>
    Array.from(el.childNodes)
      .filter((n) => n.nodeType === Node.TEXT_NODE)
      .map((n) => n.textContent ?? "")
      .join("")
      .replace(/\s+/g, " ")
      .trim();
  const out: RawLabel[] = [];
  for (const run of Array.from(document.querySelectorAll("svg text, svg tspan"))) {
    if (run.closest(SKIP)) continue;
    const content = ownText(run);
    if (!content) continue;
    if (!visible(run)) continue;
    // Paint order and shape lookups go by the enclosing <text>.
    const text = run.tagName.toLowerCase() === "tspan" ? (run.closest("text") ?? run) : run;
    const box = run.getBoundingClientRect();
    if (box.width < 1 || box.height < 1) continue;
    const svg = rootSvg(text);
    if (!svg) continue;
    const cs = getComputedStyle(run);
    if (!cs.fill || cs.fill === "none") continue;
    const groupOpacity = opacityChain(run);
    const alpha = parseFloat(cs.fillOpacity || "1") * groupOpacity;
    if (alpha <= 0.05) continue;
    // Rendered size: the font size in user units times the drawing's scale.
    const ctm = (text as SVGGraphicsElement).getScreenCTM();
    const scale = ctm ? Math.sqrt(Math.abs(ctm.a * ctm.d - ctm.b * ctm.c)) : 1;
    const fontPx = parseFloat(cs.fontSize || "16") * scale;
    const weight = parseInt(cs.fontWeight || "400", 10) || 400;
    const x = box.left + box.width / 2;
    const y = box.top + box.height / 2;
    const layers = pageLayers(svg);
    let byEye: string | null = null;
    for (const s of shapes(svg)) {
      if (s.el === (text as any)) continue;
      // Only what is painted before the label lies under it.
      if (!(s.el.compareDocumentPosition(text) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      if (s.el.contains(text)) continue;
      if (!contains(s, x, y)) continue;
      if (s.byEye) {
        // An opaque gradient hides what was under it; a later solid shape can cover it again.
        byEye = s.byEye;
        layers.push({ color: "", alpha: s.layer.alpha, kind: "by-eye" });
      } else {
        if (s.layer.alpha >= 0.999) byEye = null;
        layers.push(s.layer);
      }
    }
    let halo: Layer | null = null;
    const stroke = cs.stroke;
    const sw = parseFloat(cs.strokeWidth || "0") * scale;
    if (stroke && stroke !== "none" && !/^url\(/.test(stroke) && sw >= 1.5 && /^stroke/.test(cs.paintOrder || "")) {
      halo = { color: stroke, alpha: parseFloat(cs.strokeOpacity || "1") * groupOpacity, kind: "halo" };
    }
    out.push({ where: describe(run), text: content.slice(0, 60), fill: cs.fill, alpha, groupOpacity, fontPx, weight, layers, halo, byEye });
  }
  return out;
}

// --- The verdict ------------------------------------------------------------

export type Finding = {
  where: string;
  text: string;
  ratio: number;
  required: number;
  fg: string;
  bg: string;
  fontPx: number;
};
export type Verdict = {
  checked: number;
  failing: Finding[];
  byEye: { where: string; text: string; why: string }[];
  /** Labels in a layer faded below FADED (a tour peeling a layer back): counted, not judged. */
  faded: number;
};

/** A label whose ancestors are this transparent has been put in the background on purpose. */
export const FADED = 0.5;

export function judge(raw: RawLabel[]): Verdict {
  const failing: Finding[] = [];
  const byEye: Verdict["byEye"] = [];
  let checked = 0;
  let faded = 0;
  for (const r of raw) {
    if ((r.groupOpacity ?? 1) < FADED) {
      faded++;
      continue;
    }
    // Composite the stack bottom-up. A "by-eye" layer (gradient, image)
    // poisons the result until an opaque solid shape covers it again.
    let bg: RGBA = [255, 255, 255, 1];
    let unknown: string | null = null;
    for (const l of r.layers) {
      if (l.kind === "by-eye" || l.kind === "image" || l.kind === "css-image") {
        if (l.kind === "css-image") continue; // a CSS background image under an SVG: its colour is the best guess
        unknown = r.byEye ?? "a gradient, pattern or image under the label";
        continue;
      }
      const c = parseColor(l.color);
      if (!c) {
        unknown = `a colour the check cannot read (${l.color})`;
        continue;
      }
      const a = c[3] * l.alpha;
      if (a >= 0.999) unknown = null;
      bg = over([c[0], c[1], c[2], a], bg);
    }
    if (r.halo) {
      const h = parseColor(r.halo.color);
      if (h) {
        bg = over([h[0], h[1], h[2], h[3] * r.halo.alpha], bg);
        if (h[3] * r.halo.alpha >= 0.999) unknown = null;
      }
    }
    if (unknown) {
      byEye.push({ where: r.where, text: r.text, why: unknown });
      continue;
    }
    const f = parseColor(r.fill);
    if (!f) {
      byEye.push({ where: r.where, text: r.text, why: `a text fill the check cannot read (${r.fill})` });
      continue;
    }
    const fg = over([f[0], f[1], f[2], f[3] * r.alpha], bg);
    const ratio = contrastRatio(fg, bg);
    const required = isLargeText(r.fontPx, r.weight) ? 3 : 4.5;
    checked++;
    if (ratio + 1e-9 < required) {
      failing.push({ where: r.where, text: r.text, ratio, required, fg: hex(fg), bg: hex(bg), fontPx: r.fontPx });
    }
  }
  return { checked, failing, byEye, faded };
}

export type Allow = { component: string; text: string; reason: string; route?: string };

/** Drop findings an allow-list entry covers. An entry with no reason is an error, not an exemption. */
export function applyAllowList(component: string, route: string, failing: Finding[], allow: Allow[]): Finding[] {
  for (const a of allow) {
    if (!a.reason || a.reason.trim().length < 10) throw new Error(`svg contrast allow-list entry for ${a.component} "${a.text}" needs a reason`);
  }
  const mine = allow.filter((a) => a.component === component && (!a.route || a.route === route));
  return failing.filter((f) => !mine.some((a) => new RegExp(a.text).test(f.text)));
}

/** One line per finding group, in the shape the axe lines take. */
export function formatFindings(state: string, failing: Finding[], limit = 6): string[] {
  if (failing.length === 0) return [];
  // Group identical (fg, bg, required) pairs so a ramp that fails on forty
  // blocks reads as one finding with forty nodes.
  const groups = new Map<string, Finding[]>();
  for (const f of failing) {
    const k = `${f.fg} on ${f.bg} (${f.ratio.toFixed(2)}:1, needs ${f.required}:1)`;
    groups.set(k, [...(groups.get(k) ?? []), f]);
  }
  const lines: string[] = [];
  for (const [k, fs] of groups) {
    const where = fs.slice(0, 3).map((f) => `"${f.text}" ${f.where}`).join(" | ");
    lines.push(`svg-text-contrast (serious, ${fs.length} node${fs.length === 1 ? "" : "s"}, ${state}): ${k} — ${where}`);
    if (lines.length >= limit) {
      lines.push(`svg-text-contrast: ${groups.size - limit} more colour pairs not shown`);
      break;
    }
  }
  return lines;
}

/**
 * Runs in the page before a scan, so the verdict does not depend on when the
 * scan lands: finite animations and transitions (a tour peeling a layer back
 * over 0.6 s) jump to their end state, and infinite ones (the lit-region
 * pulse) are held at their first frame. Returns how many were held; call
 * resumeAnimations afterwards to restart them.
 */
export function settleAnimations(): number {
  const held: Animation[] = [];
  for (const a of document.getAnimations()) {
    const timing = a.effect?.getComputedTiming();
    if (timing && timing.iterations === Infinity) {
      a.pause();
      a.currentTime = 0;
      held.push(a);
    } else {
      try {
        a.finish();
      } catch {
        /* an animation with no end */
      }
    }
  }
  (window as unknown as { __svgContrastHeld?: Animation[] }).__svgContrastHeld = held;
  return held.length;
}

export function resumeAnimations(): void {
  const w = window as unknown as { __svgContrastHeld?: Animation[] };
  for (const a of w.__svgContrastHeld ?? []) a.play();
  w.__svgContrastHeld = [];
}

/** Collect and judge the labels on the page as it stands now. */
export async function scanSvgContrast(page: Page): Promise<Verdict> {
  await page.evaluate(settleAnimations);
  try {
    const raw = await page.evaluate(collectSvgText);
    return judge(raw);
  } finally {
    await page.evaluate(resumeAnimations).catch(() => {});
  }
}
