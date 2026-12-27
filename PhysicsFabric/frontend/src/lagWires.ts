// DCI-393: a spine link drawn as the wires of its LAG. Pure layout and
// counting, so it is tested without a DOM. Which members can carry a flow
// comes from the engine (`ecmp.litMembers`, `ecmp.downlinkLitMembers`);
// nothing here decides it.

import type { Segment } from "./linkGlyphs";

export type WireState = "lit" | "one-way" | "dark";

export interface LagWire {
  member: number;
  seg: Segment;
  state: WireState;
  up: boolean;
  down: boolean;
}

/** Distance between neighbouring wires of one LAG, in map units: 0.5 for a
 *  pair, narrowing so that eight wires still span no more than 1.75. */
export function wirePitch(members: number): number {
  if (!(members > 1)) return 0;
  return Math.min(0.5, 1.75 / (members - 1));
}

/** The members of one LAG as parallel segments either side of the link's own
 *  line, in member order. `litUp` and `litDown` are the members a flow can
 *  take in each direction; a wire in neither is dark. */
export function lagWires(
  link: Segment,
  members: number,
  litUp: readonly number[] | null | undefined,
  litDown: readonly number[] | null | undefined,
): LagWire[] {
  const m = Math.max(1, Math.floor(members));
  const dx = link.x2 - link.x1;
  const dy = link.y2 - link.y1;
  const len = Math.hypot(dx, dy);
  const nx = len > 0 ? -dy / len : 1;
  const ny = len > 0 ? dx / len : 0;
  const pitch = wirePitch(m);
  const up = new Set(litUp ?? []);
  const down = new Set(litDown ?? []);
  return Array.from({ length: m }, (_, b) => {
    const off = (b - (m - 1) / 2) * pitch;
    const isUp = up.has(b);
    const isDown = down.has(b);
    return {
      member: b,
      seg: {
        x1: link.x1 + nx * off, y1: link.y1 + ny * off,
        x2: link.x2 + nx * off, y2: link.y2 + ny * off,
      },
      state: isUp && isDown ? "lit" : isUp || isDown ? "one-way" : "dark",
      up: isUp,
      down: isDown,
    };
  });
}

export interface LagSummary {
  members: number;
  wires: number;       // per leaf: live spines x members
  reachedUp: number;
  reachedDown: number;
  dark: number;        // wires no flow takes in either direction
}

/** Per-leaf wire counts from the engine's ECMP readout, or null with no LAG. */
export function lagSummary(
  ecmp:
    | {
        lagMembers?: number | null;
        linksPerGroup: number;
        litMembers?: number[][] | null;
        downlinkLitMembers?: number[][] | null;
      }
    | null
    | undefined,
): LagSummary | null {
  if (!ecmp || !ecmp.lagMembers || ecmp.lagMembers < 2) return null;
  const up = ecmp.litMembers ?? [];
  const down = ecmp.downlinkLitMembers ?? [];
  const count = (rows: number[][]) => rows.reduce((n, r) => n + r.length, 0);
  let either = 0;
  for (let a = 0; a < Math.max(up.length, down.length); a++) {
    either += new Set([...(up[a] ?? []), ...(down[a] ?? [])]).size;
  }
  return {
    members: ecmp.lagMembers,
    wires: ecmp.linksPerGroup,
    reachedUp: count(up),
    reachedDown: count(down),
    dark: ecmp.linksPerGroup - either,
  };
}

/** One sentence for the map's accessible name. */
export function lagDescription(s: LagSummary | null): string {
  if (!s) return "";
  const base = `Each spine link is a LAG of ${s.members} wires, ${s.wires} per leaf.`;
  if (s.dark > 0) {
    return `${base} The LAG hash reaches ${s.wires - s.dark} of them; ${s.dark} carry no flow and are drawn gray and dashed.`;
  }
  if (s.reachedUp < s.wires || s.reachedDown < s.wires) {
    return `${base} Every wire carries flows in at least one direction: ${s.reachedUp} going up, ${s.reachedDown} coming down.`;
  }
  return `${base} All of them carry flows.`;
}
