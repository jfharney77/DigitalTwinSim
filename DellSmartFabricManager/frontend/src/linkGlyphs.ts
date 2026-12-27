import type { LinkState } from "./types";

// DCI-351. The trace carries two views of every cable: where it is
// (cabledSpine / cabledPort) and where the manager last read it
// (observedSpine / observedPort). These helpers turn a step's link table into
// the marks the map draws about the difference. Pure: no React, no DOM, and
// nothing here is a number the engine did not emit.

export type LinkTone = "unread" | "match" | "mismatch" | "unverified" | "traffic";

export interface LinkGlyph {
  id: string;
  leaf: string;
  leafPort: string;
  // The cable, where it really is.
  real: { spine: string; port: string; tone: LinkTone };
  // The manager's reading, when it names a different end from the cable's.
  ghost: { spine: string; port: string } | null;
}

export interface BlueprintNotch {
  spine: string;
  port: string;
  leaf: string;
}

// A reading is stale when it exists and names an end the cable is not on.
export function readingIsStale(l: LinkState): boolean {
  return (
    l.observedSpine != null &&
    (l.observedSpine !== l.cabledSpine || l.observedPort !== l.cabledPort)
  );
}

export function linkGlyphs(links: LinkState[]): LinkGlyph[] {
  return links.map((l) => {
    const stale = readingIsStale(l);
    // A status computed from a reading of another port says nothing about
    // the port the cable is on now: unverified, whatever `status` says.
    const tone: LinkTone = stale
      ? "unverified"
      : l.carrying
        ? "traffic"
        : l.status;
    return {
      id: l.id,
      leaf: l.leaf,
      leafPort: l.leafPort,
      real: { spine: l.cabledSpine, port: l.cabledPort, tone },
      ghost: stale ? { spine: l.observedSpine as string, port: l.observedPort as string } : null,
    };
  });
}

// One tick per spine port the blueprint assigns, with the leaf it expects.
export function blueprintNotches(links: LinkState[]): BlueprintNotch[] {
  return links.map((l) => ({ spine: l.blueprintSpine, port: l.blueprintPort, leaf: l.leaf }));
}

// The spine a leaf depends on alone, or null when it has two. `downLink` is a
// link whose leaf port is shut (the hand-fix scenario): its cable is still
// plugged in, but it is no way out.
export function onlySpine(links: LinkState[], leaf: string, downLink?: string | null): string | null {
  const mine = links.filter((l) => l.leaf === leaf && l.id !== downLink);
  const spines = new Set(mine.map((l) => l.cabledSpine));
  return spines.size === 1 ? [...spines][0] : null;
}

// Leaves one spine failure from isolation, read from the cables themselves
// (never from the manager's reading), in the link table's leaf order.
export function oneSpineLeaves(links: LinkState[], downLink?: string | null): string[] {
  const leaves = [...new Set(links.map((l) => l.leaf))];
  return leaves.filter((leaf) => onlySpine(links, leaf, downLink) !== null);
}

// "L3" for leaf-3: the label on a blueprint tick.
export function notchLabel(leaf: string): string {
  const n = leaf.match(/(\d+)$/);
  return n ? `L${n[1]}` : leaf;
}

// "leaf-3" -> "leaf 3", as the rest of the twin's prose writes it.
export function switchName(id: string): string {
  return id.replace("-", " ");
}

// Fill a leveled sentence's {placeholders}; an unknown one is left as written.
export function fillNote(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (whole, key: string) =>
    key in values ? values[key] : whole,
  );
}
