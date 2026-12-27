// Pure helpers for the closet map: where each of the 48 port squares sits,
// the budget bar's segments, and the words for both. No React, no DOM, so
// `npm test` (node --test) can run them.
import type { PortState } from "./types.ts";

export const PORT_STATE_LABEL: Record<PortState, string> = {
  empty: "nothing plugged in",
  off: "switch off",
  powered: "powered",
  denied: "denied, no room in the budget",
  shed: "turned off on this step",
};

// 1274 -> "1,274 W"; 2096.5 -> "2,096.5 W".
export function fmtW(watts: number): string {
  const whole = Math.abs(watts - Math.round(watts)) < 1e-9;
  return `${watts.toLocaleString("en-US", {
    minimumFractionDigits: whole ? 0 : 1,
    maximumFractionDigits: whole ? 0 : 1,
  })} W`;
}

export interface Cage {
  x: number;
  y: number;
  w: number;
  h: number;
  // Port number on the faceplate, 1 to 48.
  port: number;
}

// Port squares inside one half of the faceplate: a block at (x, y) of width
// w and height h holding `count` ports in two rows, odd numbers on top the
// way a switch is numbered. `first` is the block's lowest port number.
export function cages(x: number, y: number, w: number, h: number, first: number, count = 24): Cage[] {
  const cols = count / 2;
  const pitch = (w - 3) / cols;
  const size = Math.min(pitch * 0.74, 2.2);
  const left = x + 1.5 + (pitch - size) / 2;
  const top = y + h - 2 * size - 1.9;
  const out: Cage[] = [];
  for (let i = 0; i < count; i++) {
    const col = Math.floor(i / 2);
    const row = i % 2;
    out.push({ x: left + col * pitch, y: top + row * (size + 0.7), w: size, h: size, port: first + i });
  }
  return out;
}

export interface BarSegments {
  // Fractions of the bar's width, 0 to 1. The scale is the ports' own sum.
  budget: number;
  reserved: number;
  demand: number;
  // True when plugged-in devices ask for more than the budget.
  short: boolean;
}

// The budget bar: everything is drawn against the sum of the ports
// (2,160 W), so the bar is full only when the feed covers every port.
export function barSegments(budgetW: number, reservedW: number, demandW: number, scaleW: number): BarSegments {
  const f = (v: number) => (scaleW > 0 ? Math.max(0, Math.min(1, v / scaleW)) : 0);
  return {
    budget: f(budgetW),
    reserved: f(Math.min(reservedW, budgetW)),
    demand: f(demandW),
    short: demandW > budgetW + 1e-9,
  };
}

// The line printed over the bar.
export function barLabel(switchOn: boolean, budgetW: number, reservedW: number): string {
  if (!switchOn) return "Switch off: no budget";
  return `${fmtW(reservedW)} reserved of ${fmtW(budgetW)}`;
}

// "120 V · 100 to 120 V line"
export function feedLabel(volts: number, line: "low" | "high"): string {
  return `${volts} V · ${line === "low" ? "100 to 120 V" : "200 to 240 V"} line`;
}

// Is supply bay n (1 or 2) delivering power on this step? Supply 2 is the
// one that is added, pulled and replaced.
export function supplyLive(bay: number, suppliesInstalled: number, switchOn: boolean): boolean {
  return switchOn && bay <= suppliesInstalled;
}

// Runs of consecutive port numbers: [24,23,22,48] -> "22 to 24, 48".
export function portRuns(ports: readonly number[]): string {
  const sorted = [...ports].sort((a, b) => a - b);
  const runs: string[] = [];
  for (let i = 0; i < sorted.length; ) {
    let j = i;
    while (j + 1 < sorted.length && sorted[j + 1] === sorted[j] + 1) j++;
    runs.push(j > i ? `${sorted[i]} to ${sorted[j]}` : `${sorted[i]}`);
    i = j + 1;
  }
  return runs.join(", ");
}

// One sentence for a screen reader: what the 48 squares and the bar show.
export function describePorts(
  states: readonly PortState[],
  budgetW: number,
  reservedW: number,
  demandW: number,
): string {
  const of = (s: PortState) => states.flatMap((st, i) => (st === s ? [i + 1] : []));
  const parts: string[] = [];
  const powered = of("powered");
  const denied = of("denied");
  const shed = of("shed");
  const off = of("off");
  if (powered.length) parts.push(`${powered.length} powered (ports ${portRuns(powered)})`);
  if (denied.length) parts.push(`${denied.length} denied (ports ${portRuns(denied)})`);
  if (shed.length) parts.push(`${shed.length} turned off on this step (ports ${portRuns(shed)})`);
  if (off.length) parts.push(`${off.length} plugged in with the switch off`);
  const empty = of("empty").length;
  if (empty) parts.push(`${empty} with nothing plugged in`);
  return (
    `PoE ports: ${parts.join(", ")}. ` +
    `Budget ${fmtW(budgetW)}, reserved ${fmtW(reservedW)}, asked for ${fmtW(demandW)}.`
  );
}
