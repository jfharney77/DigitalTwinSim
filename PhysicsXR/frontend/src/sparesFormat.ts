// DCI-074: how the spares table words a chance. Pure, tested with `npm test`.

/** A chance in percent, with enough digits to tell small ones apart. */
export function pct(p: number): string {
  if (p <= 0) return "0%";
  if (p < 0.005) return "<0.01%";
  if (p < 10) return `${p.toFixed(2)}%`;
  return `${p.toFixed(1)}%`;
}

/** "about 1 visit in 14" for a chance in percent; empty when it is too
 * small or too large for the phrase to help. */
export function oneIn(p: number): string {
  if (p < 0.1 || p > 50) return "";
  return `about 1 visit in ${Math.round(100 / p)}`;
}

/** "keep 2" with the unit worded for the part. */
export function keepText(n: number, label: string): string {
  if (n === 0) return "none";
  const noun = label === "Power supply" ? (n === 1 ? "supply" : "supplies")
    : label === "Fan" ? (n === 1 ? "fan" : "fans")
    : n === 1 ? "drive" : "drives";
  return `${n} ${noun}`;
}

export function usd(x: number): string {
  return x >= 100 ? `$${x.toFixed(0)}` : `$${x.toFixed(2)}`;
}
