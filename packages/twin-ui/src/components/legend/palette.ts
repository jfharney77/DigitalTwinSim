// One palette for region kinds, keyed by kind family. The data is generated:
// scripts/gen_palette.py writes palette.json from the repo's single
// kind-to-family mapping (scripts/gen_thumbnails.py) and checks every pair of
// family colours under deuteranopia and protanopia. Nothing here picks a colour.
import data from "./palette.json";

export type KindFamily =
  | "compute"
  | "memory"
  | "storage"
  | "network"
  | "power"
  | "cooling"
  | "management"
  | "security"
  | "ghost"
  | "other";

export interface FamilyColours {
  label: string;
  /** The family colour itself: text on the dark diagram, and the legend swatch. */
  base: string;
  /** A region at rest. */
  fill: string;
  /** A region the current step lights: brighter, never a different hue. */
  activeFill: string;
  stroke: string;
  text: string;
}

export const FAMILY_ORDER = data.order as KindFamily[];
export const FAMILY_COLOURS = data.families as Record<KindFamily, FamilyColours>;

const KINDS = data.kinds as Record<string, string>;
const GHOSTS = new Set<string>(data.ghostKinds);
const unseen = new Set<string>();

/** Kinds drawn as absent, hypothetical or somebody else's: outlined in dots. */
export function isGhostKind(kind: string): boolean {
  return GHOSTS.has(kind.toLowerCase());
}

/**
 * A kind's family. A kind the mapping does not place is "other" (neutral); a
 * kind the generated file has never seen is also "other" and is remembered in
 * `unseenKinds()` so a new twin's kinds are noticed, not silently grey.
 */
export function familyOf(kind: string): KindFamily {
  if (isGhostKind(kind)) return "ghost";
  const family = KINDS[kind] ?? KINDS[kind.toLowerCase()];
  if (family === undefined) {
    unseen.add(kind);
    return "other";
  }
  return family as KindFamily;
}

/** Kinds asked about that palette.json does not list (run scripts/gen_palette.py). */
export function unseenKinds(): string[] {
  return [...unseen].sort();
}

export interface KindStyle {
  fill: string;
  stroke: string;
  text: string;
}

function record<K extends string, V>(kinds: readonly K[], value: (kind: K) => V): Record<K, V> {
  const out = {} as Record<K, V>;
  for (const k of kinds) out[k] = value(k);
  return out;
}

/** The resting look of each of a twin's kinds, from its family. */
export function kindStyles<K extends string>(kinds: readonly K[]): Record<K, KindStyle> {
  return record(kinds, (k) => {
    const c = FAMILY_COLOURS[familyOf(k)];
    return { fill: c.fill, stroke: c.stroke, text: c.text };
  });
}

/** The lit fill of each of a twin's kinds. */
export function kindActiveFills<K extends string>(kinds: readonly K[]): Record<K, string> {
  return record(kinds, (k) => FAMILY_COLOURS[familyOf(k)].activeFill);
}

/** The legend swatch of each of a twin's kinds. */
export function kindSwatches<K extends string>(kinds: readonly K[]): Record<K, string> {
  return record(kinds, (k) => FAMILY_COLOURS[familyOf(k)].stroke);
}
