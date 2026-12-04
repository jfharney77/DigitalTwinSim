// The text alternative for a map, generated from the same data the map is
// drawn from: region labels, kinds, and which regions the current step lights.
import type { MapRegion } from "./neighbour";

export function regionName(r: MapRegion, kindLabel?: (kind: string) => string): string {
  const kind = r.kind ? kindLabel?.(r.kind) ?? r.kind : "";
  const label = (r.label ?? "").trim();
  if (label && kind && label.toLowerCase() !== kind.toLowerCase()) return `${label}, ${kind}`;
  return label || kind || r.id;
}

const shortName = (r: MapRegion, kindLabel?: (kind: string) => string) =>
  (r.label ?? "").trim() || (r.kind ? kindLabel?.(r.kind) ?? r.kind : "") || r.id;

/** The most region names one announcement spells out. */
export const MAX_ANNOUNCED = 12;

/** What the live region says when the step changes. */
export function litSentence(
  regions: readonly MapRegion[],
  active: ReadonlySet<string>,
  kindLabel?: (kind: string) => string,
): string {
  const lit = regions.filter((r) => active.has(r.id)).map((r) => shortName(r, kindLabel));
  if (lit.length === 0) return "Nothing is lit on this step.";
  if (lit.length > MAX_ANNOUNCED) {
    // A die with a hundred busy blocks is a count, not a roll call.
    return `Lit on this step: ${lit.length} of ${regions.length} regions, ${lit
      .slice(0, MAX_ANNOUNCED)
      .join(", ")} and ${lit.length - MAX_ANNOUNCED} more.`;
  }
  return `Lit on this step: ${lit.join(", ")}.`;
}

/** The long description the diagram points at with aria-describedby. */
export function describeMap(
  name: string,
  regions: readonly MapRegion[],
  active: ReadonlySet<string> | null,
  kindLabel?: (kind: string) => string,
  camera = true,
): string {
  const parts = regions.map((r) => regionName(r, kindLabel));
  const count = regions.length === 1 ? "1 region" : `${regions.length} regions`;
  return (
    `${name}: a diagram of ${count}. ` +
    (active ? `${litSentence(regions, active, kindLabel)} ` : "") +
    `Regions: ${parts.join("; ")}. ` +
    "Tab moves into the regions, arrow keys move to the nearest region in that direction, " +
    "Enter activates a region, Escape returns to the whole diagram." +
    (camera ? " On the whole diagram, plus and minus zoom, arrow keys pan and zero resets the view." : "")
  );
}
