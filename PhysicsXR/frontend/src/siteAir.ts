// Pure wording for the site-air card (DCI-288). Every number comes from the
// backend's summary; nothing is recomputed here.

import type { Environment, MetalLife, SiteAir } from "./types";

/** The site-air inputs a request carries, or none at all when the model is
 *  off: the backend then answers exactly as it always has. */
export const SITE_AIR_DEFAULTS = {
  rhPct: 60,
  silverRateAMonth: 150,
  copperRateAMonth: 250,
  chemFilterEff: 0,
  poweredFraction: 1,
};

export function withSiteAir(env: Environment, on: boolean): Environment {
  if (on) return { ...SITE_AIR_DEFAULTS, ...env };
  const next = { ...env };
  delete next.rhPct;
  delete next.silverRateAMonth;
  delete next.copperRateAMonth;
  delete next.chemFilterEff;
  delete next.poweredFraction;
  return next;
}

export function years(value: number | null): string {
  if (value === null) return "no limit";
  if (value >= 200) return "over 200 y";
  return value >= 10 ? `${value.toFixed(0)} y` : `${value.toFixed(1)} y`;
}

export function percent(value: number): string {
  if (value === 0) return "0%";
  return value < 0.1 ? "under 0.1%" : `${value.toFixed(1)}%`;
}

/** "78 times slower than the coupon while running". */
export function ratioLine(metal: MetalLife): string {
  if (metal.offOverOn === null) return "no rate while running";
  const x = metal.offOverOn;
  if (x >= 1.05) return `${x >= 10 ? x.toFixed(0) : x.toFixed(1)} times faster switched off than running`;
  if (x <= 0.95) return `${(1 / x).toFixed(1)} times faster running than switched off`;
  return "the same running or switched off";
}

/** Which side of the 60% line the board is on, running and off. */
export function humidityLine(air: SiteAir): string {
  const side = (wet: boolean) => (wet ? "at or above" : "below");
  return `running ${air.boardRhPct.toFixed(0)}% (${side(air.wetDustOn)} the 60% line) · off ${air.inletRhPct.toFixed(0)}% (${side(air.wetDustOff)})`;
}

const CONSTANT_LABEL: Record<string, string> = {
  n: "humidity exponent",
  beta: "wet-dust step height",
  h_d: "wet-dust humidity",
  w: "step width",
  ea_ev: "activation energy",
};

/** The estimate the running life leans on most, or null when none moves it
 *  (a server that is never on is the coupon itself). */
export function leansOn(air: SiteAir): string | null {
  const entries = Object.entries(air.lifeSensitivity).filter(([, v]) => Math.abs(v) >= 0.05);
  if (entries.length === 0) return null;
  const [name, value] = entries.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
  return `${CONSTANT_LABEL[name] ?? name}: 1% more moves the life ${value > 0 ? "+" : "−"}${Math.abs(value).toFixed(1)}%`;
}
