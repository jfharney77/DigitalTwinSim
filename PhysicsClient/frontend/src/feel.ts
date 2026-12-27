// Two readouts that are about a person, not the machine: how loud the fan is
// beside the room it is in (DCI-064) and what a hand feels on the shell
// (DCI-105). Pure, so `npm test` runs it without a DOM. The physics is the
// engine's (backend/app/engine.py: fan_noise_dba, contact_temp_c); this file
// only words the numbers the trace already carries.
import type { ShellMaterial, SimState, SkinCapMode } from "./types.ts";

export const SKIN_CAP_C = 46;

/** Loudness beside the room, by the rule of thumb that 10 dB sounds twice as loud. */
export function loudnessRatio(noiseDba: number, roomDba: number): number {
  return 2 ** ((noiseDba - roomDba) / 10);
}

/** The words beside the noise figure. The 10 dB rule is a rule of thumb, and the phrase says so. */
export function loudnessPhrase(noiseDba: number, roomDba: number): string {
  const over = noiseDba - roomDba;
  if (over < 0.05) return "the room alone";
  if (over < 1) return "barely above the room";
  const ratio = loudnessRatio(noiseDba, roomDba);
  const shown = ratio >= 9.95 ? ratio.toFixed(0) : ratio.toFixed(1);
  return `about ${shown}× as loud as the room, by the 10 dB rule of thumb`;
}

/** The fan's own level, with the room's energy taken back out; null when the fan cannot be told from the room. */
export function fanAloneDba(noiseDba: number, roomDba: number): number | null {
  const e = 10 ** (noiseDba / 10) - 10 ** (roomDba / 10);
  return e > 0 && noiseDba - roomDba >= 0.05 ? 10 * Math.log10(e) : null;
}

export const MATERIAL_LABEL: Record<ShellMaterial, string> = {
  "not-stated": "not stated",
  "aluminium": "aluminium",
  "magnesium-alloy": "magnesium alloy",
  "glass": "glass",
  "abs": "ABS plastic",
};

/** Which surface the hand is on: the underside on a lap, otherwise the palm rest. */
export function touchedSurface(s: SimState): "underside" | "palm rest" {
  return s.onLap ? "underside" : "palm rest";
}

/**
 * What the hand feels on the surface it is on, or null when the build names
 * no material for it. On a lap the contact lasts, so it is the long-contact
 * value (the surface temperature); otherwise the first seconds of a touch.
 */
export function feelsC(s: SimState): number | null {
  if (s.skinContactC == null) return null;
  return s.onLap ? s.skinContactLongC : s.skinContactC;
}

/** The temperature the skin cap is compared with on this tick. */
export function governedC(s: SimState, mode: SkinCapMode): number {
  if (mode === "contact" && !s.onLap && s.skinContactC != null) return s.skinContactC;
  return s.skinTempC;
}

/** The skin zone's second line on the map: both numbers, or the surface and why there is no second. */
export function skinZoneLabel(s: SimState): string {
  const surface = `surface ${s.skinTempC.toFixed(0)}°`;
  const feels = feelsC(s);
  if (feels == null) return `${surface} · shell material not stated`;
  return s.onLap
    ? `${surface} · on a lap it feels the same, ${feels.toFixed(0)}°`
    : `${surface} · feels ${feels.toFixed(0)}° to a short touch`;
}

/** The instruments row beside the surface temperature. */
export function feelsPhrase(s: SimState): string {
  const feels = feelsC(s);
  if (feels == null) return "material not stated";
  return s.onLap
    ? `${feels.toFixed(1)} °C, long contact on a lap`
    : `${feels.toFixed(1)} °C, short touch of the ${touchedSurface(s)}`;
}
