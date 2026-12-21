import type { OnUps, RideThroughVariant, RoomLine, RoomSettings } from "./types";

// When the cooling stops (DCI-283), the frontend's half. Pure: names, time
// formatting, the chart's scale and the gauge's sentence. Every number drawn
// comes from POST /api/ridethrough; nothing here recomputes the room.

export const ON_UPS: OnUps[] = ["none", "fans", "fans-and-pumps"];

// The defaults the backend's RoomSettings carries (models.py); the panel
// starts from these when a scenario has no room of its own.
export const ROOM_DEFAULTS: RoomSettings = {
  volumeM3: 72,
  envelopeM2: 108,
  envelope: "concrete",
  coilWaterL: 50,
  loopWaterM3: 0.5,
  onUps: "none",
  stopAtS: 120,
  restartAfterS: 600,
};

export function onUpsName(v: OnUps, plain: boolean): string {
  switch (v) {
    case "none":
      return plain ? "Nothing on the battery" : "Nothing on the UPS";
    case "fans":
      return plain ? "Cooling-unit fans on the battery" : "Cooling-unit fans on the UPS";
    case "fans-and-pumps":
      return plain ? "Fans and water pumps on the battery" : "Fans and pumps on the UPS";
  }
}

// "48 s" under two minutes, "6.4 min" above, "not reached" for null.
export function duration(s: number | null | undefined): string {
  if (s == null) return "not reached";
  if (s < 120) return `${Math.round(s)} s`;
  return `${(s / 60).toFixed(1)} min`;
}

// The chart's temperature axis: from just under the supply to the first
// multiple of 5 at or above the hottest air, and at least 40 °C so the
// three ASHRAE lines are always on it.
export function axis(variants: RideThroughVariant[], supplyC: number): [number, number] {
  const peak = Math.max(...variants.map((v) => v.peakAirC), supplyC);
  const lo = Math.floor((supplyC - 2) / 5) * 5;
  const hi = Math.max(40, Math.ceil((peak + 0.5) / 5) * 5);
  return [lo, hi];
}

export function yOf(tempC: number, lo: number, hi: number, h: number): number {
  const t = Math.min(hi, Math.max(lo, tempC));
  return h - ((t - lo) / (hi - lo)) * h;
}

// One point per second is more than a 300-unit chart can show: keep every
// `stride`-th point and always the last.
export function linePath(
  series: number[], w: number, h: number, lo: number, hi: number, stride = 5,
): string {
  const n = series.length;
  if (n === 0) return "";
  const out: string[] = [];
  for (let i = 0; i < n; i += stride) {
    const x = n > 1 ? (i / (n - 1)) * w : 0;
    out.push(`${out.length ? "L" : "M"}${x.toFixed(1)},${yOf(series[i], lo, hi, h).toFixed(1)}`);
  }
  if ((n - 1) % stride !== 0) {
    out.push(`L${w.toFixed(1)},${yOf(series[n - 1], lo, hi, h).toFixed(1)}`);
  }
  return out.join(" ");
}

// The lines that fit on the axis, coolest first.
export function shownLines(lines: RoomLine[], hi: number): RoomLine[] {
  return lines.filter((l) => l.tempC <= hi);
}

// What the gauge says at the playback cursor for one variant.
export function gaugeText(
  v: RideThroughVariant, lines: RoomLine[], cursor: number, stopAtS: number, plain: boolean,
): string {
  const i = Math.min(Math.max(cursor, 0), v.airC.length - 1);
  const air = v.airC[i];
  const left = v.rideThroughS[i];
  const next = lines.find((l) => l.tempC > air);
  const at = `${air.toFixed(1)} °C`;
  if (i < stopAtS) {
    return plain
      ? `Room air ${at}. The cooling is still running.`
      : `Room air ${at}; cooling running.`;
  }
  if (left == null || !next) {
    return plain
      ? `Room air ${at}, and not getting warmer right now.`
      : `Room air ${at}, not rising.`;
  }
  return plain
    ? `Room air ${at}. If it keeps warming this fast it reaches ${next.tempC.toFixed(0)} °C in ${duration(left)}.`
    : `Room air ${at}; ${duration(left)} to ${next.tempC.toFixed(0)} °C at the present rate.`;
}

// The same settings with one changed; the played inlet events no longer
// match, so the caller clears them.
export function withRoom(room: RoomSettings | null | undefined, change: Partial<RoomSettings>): RoomSettings {
  return { ...(room ?? ROOM_DEFAULTS), ...change };
}

// For use mid-sentence: only the first letter drops, so "UPS" stays.
export function lowerFirst(s: string): string {
  return s.charAt(0).toLowerCase() + s.slice(1);
}
