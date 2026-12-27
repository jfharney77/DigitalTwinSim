// DCI-321 and DCI-324: the pure parts of the login ladder, the directory card
// and the storm chart. No React, so they run under node (test/).
import type { DeviceRung } from "./types.ts";

export const RUNGS = 4;

export interface Ladder {
  // Bottom rung first: address, registered, zoned, session.
  lit: boolean[];
  // What the top rung shows for a target: the hosts logged in to it.
  count: number | null;
  label: string;
}

const NAMES = ["no address", "address", "registered", "zoned", "session"];

// A host climbs four rungs. A target opens no session of its own, so its top
// rung counts the hosts logged in to it instead.
export function ladder(rung: number, kind: "host" | "storage", sessions = 0): Ladder {
  const r = Math.max(0, Math.min(RUNGS, Math.floor(rung)));
  if (kind === "host") {
    return {
      lit: [1, 2, 3, 4].map((n) => r >= n),
      count: null,
      label: r === 0 ? "not logged in" : `rung ${r} of ${RUNGS}, ${NAMES[r]}`,
    };
  }
  const top = Math.min(r, 3);
  const base = top === 0 ? "not logged in" : `rung ${top} of 3, ${NAMES[top]}`;
  return {
    lit: [top >= 1, top >= 2, top >= 3, sessions > 0],
    count: top >= 3 ? sessions : null,
    label:
      top >= 3 ? `${base}, ${sessions} ${sessions === 1 ? "host" : "hosts"} logged in` : base,
  };
}

export interface DirectoryLine {
  target: string;
  struck: boolean;
}

// The card on a host: what the name server returned, then anything the host
// aimed at anyway and was refused, struck through.
export function directoryLines(sees: readonly string[], refused: readonly string[]): DirectoryLine[] {
  return [
    ...sees.map((target) => ({ target, struck: false })),
    ...refused.filter((t) => !sees.includes(t)).map((target) => ({ target, struck: true })),
  ];
}

// "stor-s2" to "s2".
export function shortName(id: string): string {
  return id.replace(/^(host|stor)-/, "");
}

// What a screen reader hears after the device's name.
export function rungWords(d: DeviceRung, label: (id: string) => string = shortName): string {
  const parts = [ladder(d.rung, d.kind, d.sessions).label];
  if (d.fcid) parts.push(`address ${d.fcid}`);
  if (d.kind === "host" && d.rung >= 3) {
    parts.push(
      d.sees.length ? `name server lists ${d.sees.map(label).join(" and ")}` : "name server lists nothing",
    );
  }
  if (d.refused.length) parts.push(`${d.refused.map(label).join(" and ")} refused, not in its directory`);
  return parts.join(", ");
}

// A bar's length on a log scale, as a share of the widest bar (0 to 1). One
// notice still shows: the scale starts a decade below 1.
export function logShare(value: number, max: number): number {
  if (value <= 0 || max <= 0) return 0;
  const top = Math.log10(Math.max(max, 1)) + 1;
  return Math.max(0, Math.min(1, (Math.log10(value) + 1) / top));
}

// 73.9 to "about 74 s", 1.0 to "about 1 s", 0.2 to "under 1 s".
export function drainWords(seconds: number): string {
  if (seconds < 0.5) return "under 1 s";
  return `about ${Math.round(seconds).toLocaleString("en-US")} s`;
}
