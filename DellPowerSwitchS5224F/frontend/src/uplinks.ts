// Pure helpers for the faceplate: where each cage sits, what each of the
// four QSFP28 ports is doing, and the words for it. No React, no DOM, so
// `npm test` (node --test) can run them.
import type { UplinkRole } from "./types.ts";

export const ROLE_LABEL: Record<UplinkRole, string> = {
  spine: "to a spine",
  vlti: "pair link",
  idle: "pair link, no peer",
  off: "not forwarding",
};

// 1.5 -> "1.5:1", 3 -> "3:1", 1.375 -> "1.375:1". 0 means nothing forwards.
export function ratioText(oversub: number): string {
  return oversub > 0 ? `${Number(oversub.toFixed(3))}:1` : "no ratio";
}

// The badge under a switch's name.
export function ratioBadge(
  forwarding: boolean,
  downGbps: number,
  uplinkGbps: number,
  oversub: number,
): string {
  if (!forwarding) return "not forwarding";
  return `${downGbps} down / ${uplinkGbps} up · ${ratioText(oversub)}`;
}

// One sentence for a screen reader: the four ports in order, then the sum.
export function describeUplinks(
  name: string,
  roles: readonly UplinkRole[],
  badge: string,
): string {
  const ports = roles.map((r, i) => `port ${i + 1} ${ROLE_LABEL[r]}`).join(", ");
  return `${name} 100 GbE ports: ${ports}. ${badge}.`;
}

export interface Cage {
  x: number;
  y: number;
  w: number;
  h: number;
  kind: "sfp" | "qsfp";
  // Index within its kind, left to right (SFP28: top row first).
  index: number;
}

// Cage rectangles inside a switch block at (x, y) of width w and height h:
// 24 SFP28 in two rows of twelve, then 4 QSFP28. Mirrored switches put the
// QSFP28 group on the side facing the other switch.
export function cages(x: number, y: number, w: number, h: number, qsfpOnRight: boolean): Cage[] {
  const out: Cage[] = [];
  const sfpW = 1.15;
  const pitch = 1.55;
  const qW = 2.3;
  const qPitch = 2.8;
  const sfpSpan = 11 * pitch + sfpW;
  const qSpan = 3 * qPitch + qW;
  const gap = w - 2 - sfpSpan - qSpan;
  const sfp0 = qsfpOnRight ? x + 1 : x + 1 + qSpan + gap;
  const q0 = qsfpOnRight ? x + 1 + sfpSpan + gap : x + 1;
  const top = y + h - 5.6;
  for (let row = 0; row < 2; row++)
    for (let c = 0; c < 12; c++)
      out.push({
        x: sfp0 + c * pitch, y: top + row * 2.2, w: sfpW, h: 1.6,
        kind: "sfp", index: row * 12 + c,
      });
  for (let q = 0; q < 4; q++)
    out.push({ x: q0 + q * qPitch, y: top + 0.3, w: qW, h: 3.2, kind: "qsfp", index: q });
  return out;
}

// Which QSFP28 cage shows role i. The roles list the pair-link ports last;
// on the left switch they are drawn rightmost (facing the peer), on the
// right switch leftmost.
export function roleAt(roles: readonly UplinkRole[], cageIndex: number, qsfpOnRight: boolean): UplinkRole {
  const i = qsfpOnRight ? cageIndex : roles.length - 1 - cageIndex;
  return roles[i] ?? "off";
}

// SFP28 cages given to the pair link in the 25 GbE build: the last
// `ports` of the bottom row (ports 23 and 24).
export function sfpOnPairLink(index: number, vltiOn: string, ports: number): boolean {
  return vltiOn === "25g" && index >= 24 - ports;
}
