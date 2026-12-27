// Drawing helpers for the false-alarm series (TI-049). Pure; every value is
// the backend's, this only places it.

export const ALARM_CHART = { width: 1000, height: 320 };

export function alarmScales(values: number[], extra: number[]) {
  const all = values.concat(extra);
  const top = Math.ceil(Math.max(...all)) + 0.5;
  const bottom = Math.floor(Math.min(...all)) - 0.5;
  const last = Math.max(1, values.length - 1);
  return {
    top,
    bottom,
    x: (slot: number) => (slot / last) * ALARM_CHART.width,
    y: (value: number) => ((top - value) / (top - bottom)) * ALARM_CHART.height,
  };
}

export type AlarmScales = ReturnType<typeof alarmScales>;

const at = (s: AlarmScales, slot: number, value: number) =>
  `${s.x(slot).toFixed(1)},${s.y(value).toFixed(1)}`;

export function seriesPath(values: number[], s: AlarmScales): string {
  return "M" + values.map((v, i) => at(s, i, v)).join("L");
}

/** The area between centre - half and centre + half. */
export function envelopePath(centre: number[], half: number, s: AlarmScales): string {
  const upper = centre.map((c, i) => at(s, i, c + half));
  const lower = centre.map((c, i) => at(s, i, c - half)).reverse();
  return `M${upper.join("L")}L${lower.join("L")}Z`;
}

/** Ticks on whole sigmas, spaced to give about six. */
export function alarmTicks(s: AlarmScales): { value: number; pct: number }[] {
  const step = Math.max(1, Math.ceil((s.top - s.bottom) / 6));
  const out = [];
  for (let value = Math.ceil(s.bottom / step) * step; value <= s.top; value += step)
    out.push({ value, pct: (s.y(value) / ALARM_CHART.height) * 100 });
  return out;
}
