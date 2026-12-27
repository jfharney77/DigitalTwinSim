// Pure helpers for the Wi-Fi access-point planner (DCI-338): the formats and
// the sentences drawn from a report. No React, no fetch; tested in test/.

export interface PortLike {
  portGbe: number;
  ipGoodputGbps: number;
  fits: boolean;
  headroomPct: number;
}

/** 3533.3 -> "3.53 Gb/s"; 880 -> "880 Mb/s". */
export function fmtRate(mbps: number): string {
  if (mbps >= 1000) return `${(mbps / 1000).toFixed(2)} Gb/s`;
  return `${Math.round(mbps)} Mb/s`;
}

/** A probability a reader can hold: "1 in 23,000", "29%", "never", "always". */
export function fmtChance(p: number): string {
  if (p <= 0) return "never";
  if (p >= 0.9995) return "always";
  if (p >= 0.01) return `${(100 * p).toFixed(p >= 0.1 ? 0 : 1)}%`;
  const odds = Number((1 / p).toPrecision(2));
  if (odds >= 1e12) return "less than 1 in a trillion";
  return `1 in ${odds.toLocaleString("en-US")}`;
}

/** 5 -> "5 GbE", 2.5 -> "2.5 GbE". */
export const fmtPort = (gbe: number) => `${gbe} GbE`;

/** Within this share of the port, the model cannot tell fit from cap. */
export const TIE_PCT = 2;

export type PortState = "caps" | "tie" | "fits";

export function portState(port: PortLike): PortState {
  if (Math.abs(port.headroomPct) < TIE_PCT) return "tie";
  return port.fits ? "fits" : "caps";
}

/** One sentence for one port speed. */
export function portSentence(port: PortLike): string {
  const name = fmtPort(port.portGbe);
  const carries = `${port.ipGoodputGbps.toFixed(2)} Gb/s`;
  const state = portState(port);
  if (state === "tie")
    return `${name} carries ${carries}, which is the access point's goodput to within the model's precision.`;
  if (state === "caps")
    return `${name} carries ${carries} and caps the access point: the radios could send ${Math.round(
      -port.headroomPct,
    )}% more than the port.`;
  return `${name} carries ${carries}, with ${Math.round(port.headroomPct)}% of the port to spare.`;
}

/** x on a 0..max scale drawn from x0 across width, clamped to the scale. */
export function scaleX(value: number, max: number, x0: number, width: number): number {
  if (max <= 0) return x0;
  return x0 + (width * Math.min(Math.max(value, 0), max)) / max;
}

/** Ring fill strength by rate: MCS 0 is faint, MCS 13 is solid. */
export function ringOpacity(mcs: number | null): number {
  if (mcs == null) return 0;
  return Number((0.12 + (0.68 * mcs) / 13).toFixed(3));
}

/** "MCS 5 to 7" for a radio's rings, innermost (fastest) first. */
export function mcsSpan(rings: { mcs: number | null }[]): string {
  const held = rings.map((r) => r.mcs).filter((m): m is number => m != null);
  if (held.length === 0) return "no link";
  const hi = Math.max(...held);
  const lo = Math.min(...held);
  const dead = rings.some((r) => r.mcs == null) ? ", and no link at the edge" : "";
  return (hi === lo ? `MCS ${hi}` : `MCS ${lo} to ${hi}`) + dead;
}
