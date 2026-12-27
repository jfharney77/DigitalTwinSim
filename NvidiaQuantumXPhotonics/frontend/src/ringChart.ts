// DCI-238: drawing helpers for the "why liquid" panel. The model is
// backend/app/ringlock.py; nothing here computes physics.

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// The bars' scale runs from nothing to one and a half times the limit.
export const SHARE_MAX = 1.5;
// The penalty chart's vertical scale, in dB, and its half-width in kelvins.
export const DB_MIN = -1;
export const DB_MAX = 6;
export const K_MAX = 16;

// Width of a bar for a share of its limit. Never thinner than a hairline, so
// a mechanism far from its limit is drawn and not missing.
export function shareWidth(w: number, share: number): number {
  return Math.max(1.5, Math.min(share / SHARE_MAX, 1) * w);
}

export function shareText(share: number): string {
  const pc = share * 100;
  return `${pc >= 10 ? pc.toFixed(0) : pc.toFixed(1)}% of its limit`;
}

export function kelvinX(b: Box, k: number): number {
  return b.x + ((k + K_MAX) / (2 * K_MAX)) * b.w;
}

export function dbY(b: Box, db: number): number {
  const v = Math.max(DB_MIN, Math.min(DB_MAX, db));
  return b.y + (1 - (v - DB_MIN) / (DB_MAX - DB_MIN)) * b.h;
}

export interface Point {
  kelvin: number;
  heated: number | null;
  unheated: number | null;
}

// A curve of dB lost against drift. Points past the flip (null) are left out,
// and the line stops where it leaves the top of the chart on the warm side.
export function lossPath(b: Box, points: Point[], key: "heated" | "unheated"): string {
  const shown: string[] = [];
  let prev: Point | null = null;
  for (const p of points) {
    const v = p[key];
    if (v === null) {
      prev = null;
      continue;
    }
    if (v > DB_MAX) {
      // Draw to the top edge once on the way out, and start from it coming in.
      const last = prev?.[key];
      if (last !== null && last !== undefined && last <= DB_MAX && prev) {
        const f = (DB_MAX - last) / (v - last);
        shown.push(at(b, prev.kelvin + f * (p.kelvin - prev.kelvin), DB_MAX));
      }
    } else {
      const last = prev?.[key];
      if (shown.length === 0 && prev && last !== null && last !== undefined && last > DB_MAX) {
        const f = (last - DB_MAX) / (last - v);
        shown.push(at(b, prev.kelvin + f * (p.kelvin - prev.kelvin), DB_MAX));
      }
      shown.push(at(b, p.kelvin, v));
    }
    prev = p;
  }
  return shown.length ? `M${shown.join("L")}` : "";
}

function at(b: Box, k: number, db: number): string {
  return `${kelvinX(b, k).toFixed(1)} ${dbY(b, db).toFixed(1)}`;
}
