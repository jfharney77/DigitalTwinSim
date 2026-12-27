// DCI-114: the words and bar widths of the protection compare strip. Pure,
// so it can be tested under node (test/protectionChart.test.ts). Every
// number is the backend's (backend/app/protection.py).
import type { ProtectionRow } from "./types.ts";

export const NODE_CHOICES = [6, 11, 24];

export interface Bars {
  usable: number; // 0..1 of the raw capacity
  spare: number; // the part of `usable` one spare node's worth holds back
  rebuild: number; // 0..1 of the slowest legal rebuild shown
}

export function bars(row: ProtectionRow, rows: readonly ProtectionRow[]): Bars {
  const slowest = Math.max(...rows.filter((r) => r.legal).map((r) => r.rebuildMinutes), 1);
  return {
    usable: row.usablePercent / 100,
    spare: row.sparePercent / 100,
    rebuild: row.legal ? row.rebuildMinutes / slowest : 0,
  };
}

export function minutes(m: number): string {
  return m >= 120 ? `${(m / 60).toFixed(1)} h (${Math.round(m)} min)` : `${m} min`;
}

// 7.69e-6 -> "1 in 130,000"
export function odds(p: number): string {
  if (p <= 0) return "none";
  const one = Math.round(1 / p);
  const digits = String(one).length;
  const rounded = Math.round(one / 10 ** (digits - 2)) * 10 ** (digits - 2);
  return `1 in ${rounded.toLocaleString("en-US")}`;
}

export function failuresText(n: number): string {
  return n === 1 ? "1 more node failure" : `${n} more node failures`;
}

export function headline(rows: readonly ProtectionRow[]): string {
  const mirror = rows.find((r) => r.scheme === "mirror");
  const ec = rows.find((r) => r.scheme === "ec82" && r.legal);
  if (!mirror || !ec) {
    return "8+2 is not legal at this size, so the trade below is mirroring against 2+2.";
  }
  const slower = Math.round(ec.rebuildMinutes / mirror.rebuildMinutes);
  const safer = Math.round(mirror.lossProbability / ec.lossProbability);
  return (
    `8+2 gives ${ec.usablePercent}% usable against ${mirror.usablePercent}%, ` +
    `rebuilds ${slower} times slower, and is still about ` +
    `${safer.toLocaleString("en-US")} times less likely to lose data during that rebuild.`
  );
}
