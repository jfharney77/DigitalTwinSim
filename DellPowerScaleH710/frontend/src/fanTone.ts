// Text and geometry for the fan-tone panel (DCI-323). Pure: every number
// comes from GET /api/vibration, and this file only words and places it.

export const CHART = { w: 760, h: 300, left: 56, right: 30, top: 40, bottom: 40 };
export const RPM_MIN = 3000;
export const RPM_MAX = 13000;

export const num = (v: number) => Math.round(v).toLocaleString("en-US");

/** A fraction of the bench rate as a percentage a reader can compare. */
export function pct(fraction: number): string {
  const p = fraction * 100;
  if (p >= 99.95) return "100%";
  if (p >= 10) return `${p.toFixed(0)}%`;
  return `${p.toFixed(1)}%`;
}

export function xOf(rpm: number): number {
  const t = (Math.min(RPM_MAX, Math.max(RPM_MIN, rpm)) - RPM_MIN) / (RPM_MAX - RPM_MIN);
  return CHART.left + t * (CHART.w - CHART.left - CHART.right);
}

export function yOf(fraction: number): number {
  const t = Math.min(1, Math.max(0, fraction));
  return CHART.top + (1 - t) * (CHART.h - CHART.top - CHART.bottom);
}

export function linePath(rows: { fanRpm: number }[], value: (i: number) => number): string {
  return rows
    .map((r, i) => `${i ? "L" : "M"}${xOf(r.fanRpm).toFixed(1)},${yOf(value(i)).toFixed(1)}`)
    .join("");
}

export function bandSentence(
  low: number | null,
  high: number | null,
  worstRpm: number,
  worstFraction: number,
): string {
  if (low === null || high === null) {
    return `No fan speed takes writes below 90% of the bench rate. The worst is ${num(worstRpm)} rpm, at ${pct(worstFraction)}.`;
  }
  return `Writes are below 90% of the bench rate between ${num(low)} and ${num(high)} rpm. The worst is ${num(worstRpm)} rpm, at ${pct(worstFraction)}.`;
}

export function choiceSentence(
  choice: "demanded" | "hold-low" | "jump-high" | "hold-low-hot",
  demandedRpm: number,
  runRpm: number,
  driveTempC: number,
  driveMaxC: number,
  fanPowerRatio: number,
): string {
  const temp = `${driveTempC.toFixed(1)} °C`;
  switch (choice) {
    case "demanded":
      return `${num(demandedRpm)} rpm is outside the band, so the fans run it.`;
    case "hold-low":
      return `The fans hold ${num(runRpm)} rpm, just under the band. The drives reach ${temp}, inside the ${driveMaxC} °C limit, and the fans use ${fanPowerRatio.toFixed(2)} times the power the curve asked for.`;
    case "jump-high":
      return `Holding the low edge would take the drives past ${driveMaxC} °C, so the fans jump to ${num(runRpm)} rpm, just over the band. The drives sit at ${temp} and the fans use ${fanPowerRatio.toFixed(2)} times the power.`;
    case "hold-low-hot":
      return `The band's far edge is past the fans' top speed, so the fans hold ${num(runRpm)} rpm and the drives reach ${temp}, over the ${driveMaxC} °C limit. Nothing the fan curve can do keeps both the writes and the limit.`;
  }
}
