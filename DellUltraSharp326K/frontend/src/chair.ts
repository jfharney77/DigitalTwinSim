// Pure helpers for the two marks DCI-272 draws on the map: the link gauge
// under the cable in use and the viewing-distance ruler under the monitor.
// No React, no DOM; unit-tested in test/chair.test.ts.

export interface GaugeInput {
  input: "none" | "thunderbolt" | "mini-dp";
  linkGbps: number;
  streamGbps: number;
  streamPctOfLink: number;
  compressedOnThisInput: string;
}

export interface Gauge {
  /** Which cable region carries the gauge. */
  cable: "cable-tb" | "cable-mdp";
  /** 0..1 of the bar to fill. A picture too big for the link fills it. */
  fraction: number;
  compressed: boolean;
  /** Under the bar. */
  text: string;
  /** Under that. */
  verdict: string;
  /** For a screen reader. */
  spoken: string;
}

const fmt = (n: number, digits: number) => n.toFixed(digits);

/** The gauge for a trace state, or null when no cable is in. */
export function gauge(s: GaugeInput): Gauge | null {
  if (s.input === "none" || s.linkGbps <= 0) return null;
  const cable = s.input === "thunderbolt" ? "cable-tb" : "cable-mdp";
  const compressed = s.compressedOnThisInput === "yes";
  const text = `${fmt(s.streamGbps, 2)} of ${fmt(s.linkGbps, 2)} Gb/s`;
  const verdict = compressed ? "compressed to fit (DSC)" : "sent uncompressed";
  return {
    cable,
    fraction: Math.min(1, s.streamPctOfLink / 100),
    compressed,
    text,
    verdict,
    spoken: compressed
      ? `The picture needs ${fmt(s.streamGbps, 2)} gigabits a second and the link carries ${fmt(s.linkGbps, 2)}, so it is compressed to fit.`
      : `The picture needs ${fmt(s.streamGbps, 2)} gigabits a second, ${fmt(s.streamPctOfLink, 1)} percent of the link's ${fmt(s.linkGbps, 2)}. It is sent uncompressed.`,
  };
}

/** The ruler's span, mm from the panel. */
export const RULER_MIN_MM = 250;
export const RULER_MAX_MM = 950;

/** Where a distance sits on the ruler, 0 at the near end to 1 at the far end. */
export function rulerFraction(mm: number, min: number = RULER_MIN_MM, max: number = RULER_MAX_MM): number {
  if (!(max > min)) return 0;
  return Math.max(0, Math.min(1, (mm - min) / (max - min)));
}

export interface RulerPanel {
  id: string;
  label: string;
  vanishMm: number;
}

export interface RulerRow {
  id: string;
  label: string;
  /** Where this panel's pixel is one arc minute wide, as a ruler fraction. */
  vanishAt: number;
  vanishText: string;
  /** Pixels per degree at the viewer's distance, to one decimal. */
  ppdText: string;
  /** True while a 20/20 eye can separate this panel's pixels. */
  resolvable: boolean;
}

export interface Ruler {
  eyeAt: number;
  eyeText: string;
  rows: RulerRow[];
  spoken: string;
}

export interface ViewerInput {
  viewerDistanceMm: number;
  pixelsPerDegree: number;
  ppdFourK: number;
  ppdFiftyTwo: number;
  resolvablePixels: boolean;
  resolvableFourK: boolean;
  resolvableFiftyTwo: boolean;
}

/** Short names for the three rows, in the order the backend sends the panels. */
export const ROW_LABEL: Record<string, string> = {
  u3224kb: "32-inch 6K",
  u3225qe: "32-inch 4K",
  u5226kw: "52-inch 6K",
};

/** The ruler for a trace state: one row a panel, and the eye's position. */
export function ruler(panels: RulerPanel[], s: ViewerInput): Ruler {
  const ppd: Record<string, number> = {
    u3224kb: s.pixelsPerDegree,
    u3225qe: s.ppdFourK,
    u5226kw: s.ppdFiftyTwo,
  };
  const seen: Record<string, boolean> = {
    u3224kb: s.resolvablePixels,
    u3225qe: s.resolvableFourK,
    u5226kw: s.resolvableFiftyTwo,
  };
  const rows = panels.map((p) => ({
    id: p.id,
    label: ROW_LABEL[p.id] ?? p.label,
    vanishAt: rulerFraction(p.vanishMm),
    vanishText: `${Math.round(p.vanishMm)} mm`,
    ppdText: fmt(ppd[p.id] ?? 0, 1),
    resolvable: seen[p.id] ?? false,
  }));
  const said = rows
    .map((r) => `${r.label}: ${r.ppdText} pixels per degree, ${r.resolvable ? "pixels can be separated" : "pixels merge"} (the line is at ${r.vanishText})`)
    .join(". ");
  return {
    eyeAt: rulerFraction(s.viewerDistanceMm),
    eyeText: `eye at ${s.viewerDistanceMm} mm`,
    rows,
    spoken: `The viewer is ${s.viewerDistanceMm} millimetres from the panel. ${said}. Sixty pixels per degree is the usual line for 20/20 vision.`,
  };
}

/** Arc minutes with the prime mark, to two decimals. */
export function arcminText(arcmin: number): string {
  return `${fmt(arcmin, 2)}′`;
}

/** Millimetres with whole inches beside them. */
export function mmAndInches(mm: number): string {
  return `${Math.round(mm)} mm (${Math.round(mm / 25.4)} in)`;
}
