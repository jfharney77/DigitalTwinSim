// DCI-016: the roofline chart's geometry, as pure functions.
//
// Every number that goes in comes from the simulate response: the die's
// bandwidth constants and tensor multipliers (profile), the ridge and the
// workload's intensity (summary), the tile-size sweep (summary.tilePoints) and
// the per-token intensities (llm). Nothing here is a model constant; the only
// literals are drawing sizes in SVG user units.
//
// The roof is P(I) = min(compute roof, bytesPerCycle x I). On log-log axes the
// memory roof is a straight line of slope one and the compute roof is flat.

export interface RooflinePointLike {
  tileSize: number;
  arithmeticIntensity: number;
  attainableMacsPerCycle: number;
}

export interface RooflineInput {
  /** Whole-run arithmetic intensity (summary.arithmeticIntensity). */
  intensity: number;
  /** summary.ridgePoint: already scaled by the tensor multiplier if active. */
  ridge: number;
  /** profile.bandwidth.bytesPerCycle. */
  bytesPerCycle: number;
  /** profile.bandwidth.macsPerCycle: the scalar compute roof. */
  scalarMacsPerCycle: number;
  /** Largest tensor multiplier the die declares (1 when it has none). */
  maxMultiplier: number;
  tilePoints?: RooflinePointLike[] | null;
  /** Per-token intensities for llm_decode's decode accounting. */
  tokenIntensities?: number[] | null;
  /** TI-001: the host link's roof and the whole offload's intensity. */
  link?: { bytesPerCycle: number; intensity: number } | null;
}

export interface Frame {
  xMin: number;
  xMax: number;
  yMin: number;
  yMax: number;
}

export const VIEW = { w: 300, h: 180 };
export const PLOT = { left: 40, right: 292, top: 20, bottom: 146 };

/** The compute roof in force: ridge x bytes per cycle. */
export function computeRoof(input: RooflineInput): number {
  return input.ridge * input.bytesPerCycle;
}

/** P(I) = min(compute roof, bytes per cycle x I). */
export function roofAt(input: RooflineInput, intensity: number): number {
  return Math.min(computeRoof(input), input.bytesPerCycle * intensity);
}

/** True when the tensor path raised the compute roof above the scalar one. */
export function tensorActive(input: RooflineInput): boolean {
  return computeRoof(input) > input.scalarMacsPerCycle * (1 + 1e-9);
}

/**
 * The fixed frame. It depends on the die (bandwidth constants, largest tensor
 * multiplier) and on the set of intensities the workload can take across the
 * tile slider, never on which tile is selected or on the execution mode, so
 * neither the tile slider nor the tensor switch rescales the axes.
 *
 * x runs from half the smallest intensity to four times the furthest ridge
 * the die can reach; y from the roof's height at xMin (so the memory roof
 * leaves from the bottom-left corner) to twice the highest compute roof.
 */
export function frame(input: RooflineInput): Frame {
  const scalarRidge = input.scalarMacsPerCycle / input.bytesPerCycle;
  const xs = [input.intensity, scalarRidge];
  for (const p of input.tilePoints ?? []) xs.push(p.arithmeticIntensity);
  for (const v of input.tokenIntensities ?? []) xs.push(v);
  if (input.link) {
    // TI-001: both ends of the link's sloped roof and the offload's dot.
    xs.push(input.link.intensity, input.scalarMacsPerCycle / input.link.bytesPerCycle);
  }
  const positive = xs.filter((v) => v > 0 && Number.isFinite(v));
  const lo = Math.min(...positive);
  const hi = Math.max(...positive);
  const xMin = lo / 2;
  const linkRidge = input.link
    ? input.scalarMacsPerCycle / input.link.bytesPerCycle
    : 0;
  const xMax = Math.max(
    4 * scalarRidge * input.maxMultiplier,
    2 * linkRidge * input.maxMultiplier,
    2 * hi,
  );
  return {
    xMin,
    xMax,
    yMin: (input.link?.bytesPerCycle ?? input.bytesPerCycle) * xMin,
    yMax: 2 * input.scalarMacsPerCycle * input.maxMultiplier,
  };
}

function lerpLog(v: number, lo: number, hi: number): number {
  return (Math.log2(v) - Math.log2(lo)) / (Math.log2(hi) - Math.log2(lo));
}

export function xPx(f: Frame, intensity: number): number {
  const t = lerpLog(Math.max(intensity, f.xMin), f.xMin, f.xMax);
  return PLOT.left + t * (PLOT.right - PLOT.left);
}

export function yPx(f: Frame, macsPerCycle: number): number {
  const t = lerpLog(Math.max(macsPerCycle, f.yMin), f.yMin, f.yMax);
  return PLOT.bottom - t * (PLOT.bottom - PLOT.top);
}

/** The roof as an SVG polyline: up the memory roof to the bend, then flat. */
export function roofPoints(f: Frame, bytesPerCycle: number, roof: number): string {
  const bend = roof / bytesPerCycle;
  return [
    [xPx(f, f.xMin), yPx(f, bytesPerCycle * f.xMin)],
    [xPx(f, bend), yPx(f, roof)],
    [xPx(f, f.xMax), yPx(f, roof)],
  ]
    .map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`)
    .join(" ");
}

/** "slope" below the ridge, "flat" at or above it: the same test as regime. */
export function roofPart(intensity: number, ridge: number): "slope" | "flat" {
  return intensity < ridge ? "slope" : "flat";
}

/** Powers of two inside [lo, hi], thinned to at most `max` evenly. */
export function log2Ticks(lo: number, hi: number, max: number): number[] {
  const first = Math.ceil(Math.log2(lo) - 1e-9);
  const last = Math.floor(Math.log2(hi) + 1e-9);
  const count = last - first + 1;
  if (count <= 0) return [];
  const step = Math.max(1, Math.ceil(count / max));
  const out: number[] = [];
  for (let e = first; e <= last; e += step) out.push(2 ** e);
  return out;
}

/** Short axis and label numbers: 0.125, 0.5, 4, 12.5, 128. */
export function fmt(v: number): string {
  if (!Number.isFinite(v)) return "";
  if (v >= 100) return String(Math.round(v));
  const digits = v >= 10 ? 1 : v >= 1 ? 2 : 3;
  return String(Number(v.toFixed(digits)));
}

export interface TileGroup {
  /** Tile sizes that share this intensity, ascending. */
  tiles: number[];
  intensity: number;
  attainable: number;
  label: string;
}

/**
 * Tile sizes that land on the same intensity share one dot (ceil(N/T) repeats
 * for neighbouring T), labelled "T=5-8".
 */
export function groupTilePoints(points: RooflinePointLike[]): TileGroup[] {
  const groups: TileGroup[] = [];
  for (const p of [...points].sort((a, b) => a.tileSize - b.tileSize)) {
    const last = groups[groups.length - 1];
    if (
      last &&
      Math.abs(last.intensity - p.arithmeticIntensity) <=
        1e-9 * Math.max(1, last.intensity)
    ) {
      last.tiles.push(p.tileSize);
    } else {
      groups.push({
        tiles: [p.tileSize],
        intensity: p.arithmeticIntensity,
        attainable: p.attainableMacsPerCycle,
        label: "",
      });
    }
  }
  for (const g of groups) {
    const a = g.tiles[0];
    const b = g.tiles[g.tiles.length - 1];
    g.label = a === b ? `T=${a}` : `T=${a}-${b}`;
  }
  return groups;
}

/**
 * Which groups get a text label: the pinned positions first (the filled dot),
 * then the rest from the largest tile down, skipping any that would sit
 * within `gap` user units of a label already placed. Every dot still carries
 * its tile sizes in a <title>.
 */
export function labelledGroups(
  xs: number[],
  pinnedXs: number[],
  gap: number,
): boolean[] {
  const taken = [...pinnedXs];
  const show = xs.map(() => false);
  for (let i = xs.length - 1; i >= 0; i--) {
    if (taken.every((t) => Math.abs(t - xs[i]) >= gap)) {
      show[i] = true;
      taken.push(xs[i]);
    }
  }
  return show;
}
