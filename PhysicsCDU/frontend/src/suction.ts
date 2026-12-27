// Pure helpers for the Suction pressure panel (DCI-318). No React, no DOM:
// tested under node (test/suction.test.ts).

export interface SuctionReading {
  suctionKpaAbs?: number;
  vapourKpa?: number;
  npshaM?: number;
  npshrM?: number;
  npshRatio?: number;
  cavitating?: boolean;
  highPointKpaAbs?: number;
  highPointBelowRoom?: boolean;
  roomKpaAbs?: number;
  tankKpaG?: number;
  pumpsAlive: number;
}

export type SuctionStatus = "stopped" | "ok" | "warning" | "cavitating";

/** The twin's warning line (npsh_margin_ratio, an estimate). */
export const MARGIN_LINE = 1.3;

export function suctionStatus(s: SuctionReading, line = MARGIN_LINE): SuctionStatus {
  if (s.pumpsAlive <= 0 || s.npshRatio == null) return "stopped";
  if (s.cavitating || s.npshRatio < 1) return "cavitating";
  return s.npshRatio < line ? "warning" : "ok";
}

/** kPa per metre of coolant, recovered from the reading itself (ρg at the
 * return temperature); 9.9 when the reading cannot give it. */
export function kpaPerMetre(s: SuctionReading): number {
  const head = (s.suctionKpaAbs ?? 0) - (s.vapourKpa ?? 0);
  if (!s.npshaM || Math.abs(s.npshaM) < 0.05) return 9.9;
  const k = head / s.npshaM;
  return k > 8 && k < 11 ? k : 9.9;
}

export interface Ladder {
  /** Right end of the scale, kPa absolute. */
  max: number;
  /** 0..1 positions along the scale. */
  vapour: number;
  need: number;
  suction: number;
  room: number;
  top: number;
  /** kPa the pumps need above zero: vapour pressure plus NPSH3 as pressure. */
  needKpa: number;
}

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

/** Where each pressure sits on a 0-to-max absolute scale. The scale ends at
 * the next 50 kPa above the largest reading, and never below 150 kPa, so a
 * run that loses its tank charge keeps a readable picture. */
export function ladder(s: SuctionReading): Ladder {
  const vapour = s.vapourKpa ?? 0;
  const suction = s.suctionKpaAbs ?? 0;
  const room = s.roomKpaAbs ?? 101.3;
  const top = s.highPointKpaAbs ?? room;
  const needKpa = vapour + (s.npshrM ?? 0) * kpaPerMetre(s);
  const largest = Math.max(suction, room, top, needKpa, 100);
  const max = Math.max(150, Math.ceil((largest + 1) / 50) * 50);
  return {
    max,
    vapour: clamp01(vapour / max),
    need: clamp01(needKpa / max),
    suction: clamp01(suction / max),
    room: clamp01(room / max),
    top: clamp01(top / max),
    needKpa,
  };
}

/** One sentence for the reader and for the drawing's description. */
export function suctionSentence(s: SuctionReading, plain: boolean): string {
  const status = suctionStatus(s);
  const top = s.highPointBelowRoom
    ? ` The top of the rack is ${((s.roomKpaAbs ?? 0) - (s.highPointKpaAbs ?? 0)).toFixed(0)} kPa below the room and draws air in.`
    : "";
  if (status === "stopped") {
    return `No pump is running, so nothing can cavitate.${top}`;
  }
  const have = (s.npshaM ?? 0).toFixed(1);
  const need = (s.npshrM ?? 0).toFixed(1);
  const ratio = (s.npshRatio ?? 0).toFixed(2);
  const head = plain
    ? `The pumps have ${have} m of pressure to spare over boiling and need ${need} m (${ratio} times what they need).`
    : `NPSH available ${have} m against ${need} m needed, ratio ${ratio}.`;
  const verdict =
    status === "cavitating"
      ? plain
        ? " That is not enough: the liquid is boiling inside the pumps."
        : " Below 1: the pumps are cavitating."
      : status === "warning"
        ? plain
          ? ` That is under the ${MARGIN_LINE} this model treats as safe.`
          : ` Under the ${MARGIN_LINE} warning line.`
        : "";
  return head + verdict + top;
}
