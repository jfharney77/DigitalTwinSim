/** Number formats for the slow-path panel. */

export function packetsText(n: number): string {
  return n.toLocaleString("en-US");
}

export function flowsText(perSecond: number): string {
  if (perSecond >= 1e6) return `${(perSecond / 1e6).toFixed(1)} million`;
  return Math.round(perSecond).toLocaleString("en-US");
}

/** Cores can be a tiny fraction (long flows) or hundreds (short ones). */
export function coresText(cores: number): string {
  if (cores < 1) return Number(cores.toPrecision(2)).toString();
  return cores.toLocaleString("en-US", { maximumFractionDigits: cores < 100 ? 1 : 0 });
}
