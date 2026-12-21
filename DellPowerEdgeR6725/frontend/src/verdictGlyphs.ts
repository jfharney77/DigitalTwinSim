import type { Order } from "./types";

// What ServerView draws of Dell's verdict (DCI-296). Every value is read from
// the order, the options (the class range and the store's heat-sink line) or
// the trace step (cold plates fitted); nothing here is computed from physics.

// The ruler runs over the whole of Tables 27 to 29: 5 to 45 °C.
export const RULER_MIN_C = 5;
export const RULER_MAX_C = 45;
// The processor bars share one scale, the largest TDP the R6725 takes.
export const CPU_SCALE_W = 500;

export const FAN_TIERS = ["STD", "HPR Silver", "HPR Platinum"] as const;
// Table 37's own letters for the three fan types, so the tier is not colour alone.
export const FAN_LETTERS = ["S", "V", "P"] as const;

export type CoolantLook = "fitted" | "absent" | "needed";

export interface VerdictGlyphs {
  // The cell's kind, for the words where it names no inlet limit.
  kind: Order["verdict"]["kind"];
  ruler: {
    minC: number;
    maxC: number;
    classId: string;
    classLo: number;
    classHi: number;
    // The cell's inlet ceiling; null where Dell's cell names none.
    ceilingC: number | null;
    // classHi minus the ceiling: the degrees a ** cell takes. 0 if none.
    gapC: number;
  };
  cpuBar: {
    watts: number;
    scaleW: typeof CPU_SCALE_W;
    lineW: number;
    // Watts past the store's heat-sink line; negative when under it.
    overW: number;
  };
  // 0 STD, 1 HPR Silver, 2 HPR Platinum; null where the cell names no fan.
  fanTier: 0 | 1 | 2 | null;
  fanName: string;
  coolant: CoolantLook;
}

export function verdictGlyphs(
  order: Order,
  from: {
    // Options.storeHeatsinkLineWatts: a backend constant with its source.
    heatsinkLineW: number;
    // The class's minimum, from Options.classes (the order carries the maximum).
    classMinC: number;
    // DLC modules fitted at the step being drawn (CoolingState.coldPlates).
    coldPlates: number;
  },
): VerdictGlyphs {
  const ceilingC = order.verdict.maxInletC;
  const tier = FAN_TIERS.indexOf(order.verdict.fan as (typeof FAN_TIERS)[number]);
  return {
    kind: order.verdict.kind,
    ruler: {
      minC: RULER_MIN_C,
      maxC: RULER_MAX_C,
      classId: order.ashrae,
      classLo: from.classMinC,
      classHi: order.classMaxInletC,
      ceilingC,
      gapC: ceilingC === null ? 0 : Math.max(0, order.classMaxInletC - ceilingC),
    },
    cpuBar: {
      watts: order.cpuTdpWatts,
      scaleW: CPU_SCALE_W,
      lineW: from.heatsinkLineW,
      overW: order.cpuTdpWatts - from.heatsinkLineW,
    },
    fanTier: tier < 0 ? null : (tier as 0 | 1 | 2),
    fanName: tier < 0 ? "" : order.verdict.fan,
    // "needed": the cell says Require DLC and no module is fitted yet, which
    // is the order as picked, before the matrix has answered in the trace.
    coolant: from.coldPlates > 0 ? "fitted" : order.dlcRequired ? "needed" : "absent",
  };
}

// The sentence under a processor's bar.
export function cpuBarText(bar: VerdictGlyphs["cpuBar"]): string {
  if (bar.overW > 0) return `${bar.overW} W over the ${bar.lineW} W line`;
  if (bar.overW < 0) return `${-bar.overW} W under the ${bar.lineW} W line`;
  return `at the ${bar.lineW} W line`;
}

// The ruler's two labels.
export function classText(r: VerdictGlyphs["ruler"]): string {
  return `${r.classId} room: ${r.classLo} to ${r.classHi} °C`;
}

export function ceilingText(g: VerdictGlyphs): string {
  const kind = g.kind;
  const c = g.ruler.ceilingC;
  if (c !== null) {
    return g.ruler.gapC > 0 ? `Dell's cell: at most ${c} °C` : `Dell's cell: up to ${c} °C`;
  }
  if (kind === "dlc-required") return "Dell's cell: Require DLC, no air inlet limit given";
  if (kind === "not-listed") return "No row in Dell's matrix, so no inlet limit";
  return "Dell's cell: not supported in this room class";
}

export function gapText(r: VerdictGlyphs["ruler"]): string {
  return r.gapC > 0 && r.ceilingC !== null ? `the room must stay at ${r.ceilingC} °C or below` : "";
}

// One sentence for a screen reader: everything the four layers draw.
export function verdictDescription(g: VerdictGlyphs): string {
  const parts = [
    `Inlet ruler, ${g.ruler.minC} to ${g.ruler.maxC} °C. ${classText(g.ruler)}. ${ceilingText(g)}.`,
  ];
  if (g.ruler.gapC > 0) parts.push(`The top ${g.ruler.gapC} °C of the class are hatched: ${gapText(g.ruler)}.`);
  parts.push(
    `Each processor: ${g.cpuBar.watts} W on a 0 to ${g.cpuBar.scaleW} W bar, ${cpuBarText(g.cpuBar)} (the store's heat-sink label).`,
  );
  if (g.fanTier !== null) {
    parts.push(`Fan wall tinted for the ${g.fanName} fan, tier ${g.fanTier + 1} of 3, letter ${FAN_LETTERS[g.fanTier]}.`);
  }
  if (g.coolant === "needed") parts.push("Coolant path dashed: Dell's table requires liquid here.");
  if (g.coolant === "fitted") parts.push("Coolant path solid: DLC modules are fitted.");
  return parts.join(" ");
}
