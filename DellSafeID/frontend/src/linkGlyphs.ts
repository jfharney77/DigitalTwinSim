// DCI-186: what crosses the link, drawn. Pure helpers for VaultView: one arrow
// per crossing on the link's lane, and a running tally at the boundary.

import type { Crossing, SignInState, VaultRegion } from "./types";

export interface Lane {
  x: number;
  y: number;
  w: number;
  h: number;
  hostX: number; // where an arrow starts or ends on the host side
  vaultX: number; // and on the chip side
}

// The link is a thin strip, so the lane reaches into the gap on either side of
// it, up to where the two zone outlines begin.
const REACH = 4;

export function linkLane(regions: VaultRegion[]): Lane | null {
  const r = regions.find((g) => g.kind === "link");
  if (!r) return null;
  return { x: r.x, y: r.y, w: r.w, h: r.h, hostX: r.x - REACH, vaultX: r.x + r.w + REACH };
}

// Arrow height from the message size, on a log scale and clamped, so that
// 4 bytes and 68 bytes can both be read.
export function arrowHeight(bytes: number): number {
  return Math.max(1.2, Math.min(3.6, 0.55 * Math.log2(1 + bytes)));
}

export interface Packet {
  label: string;
  bytes: number;
  klass: Crossing["klass"];
  toVault: boolean;
  x1: number; // tail
  x2: number; // tip
  y: number; // centre
  h: number;
}

export function packetGlyphs(crossings: Crossing[], lane: Lane): Packet[] {
  let top = lane.y + 4;
  return crossings.map((c) => {
    const h = arrowHeight(c.sizeBytes);
    const toVault = c.direction === "to-vault";
    const y = top + 2.2 + h / 2; // room above for the byte label
    top = y + h / 2 + 0.8;
    return {
      label: c.label,
      bytes: c.sizeBytes,
      klass: c.klass,
      toVault,
      x1: toVault ? lane.hostX : lane.vaultX,
      x2: toVault ? lane.vaultX : lane.hostX,
      y,
      h,
    };
  });
}

export interface Count {
  messages: number;
  bytes: number;
}

export interface Tally {
  commandsIn: Count;
  answersOut: Count;
  credentialsOut: Count; // credential-class crossings, whichever way
  heldInVault: number; // credential bytes in the chip at the cursor
}

// Cumulative over the trace up to and including the cursor.
export function tally(trace: SignInState[], upTo: number): Tally {
  const t: Tally = {
    commandsIn: { messages: 0, bytes: 0 },
    answersOut: { messages: 0, bytes: 0 },
    credentialsOut: { messages: 0, bytes: 0 },
    heldInVault: trace[Math.min(upTo, trace.length - 1)]?.credentialBytesInVault ?? 0,
  };
  for (const s of trace.slice(0, upTo + 1)) {
    for (const c of s.crossings) {
      const row = c.klass === "credential" ? t.credentialsOut : c.direction === "to-vault" ? t.commandsIn : t.answersOut;
      row.messages += 1;
      row.bytes += c.sizeBytes;
    }
  }
  return t;
}
