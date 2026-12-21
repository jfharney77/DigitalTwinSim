// DCI-379: the geometry and wording of the "After six" chart. Pure; every
// temperature, time and watt comes from GET /api/evening.
import { PLOT, xAt } from "./heatPlot.ts";
import type { EveningBand, EveningResponse } from "./types.ts";

// The hour on the wall clock when the air conditioning stops (the trace's
// "at six").
export const STOP_HOUR = 18;
// The chart's floor: a little under the room's 23 °C start.
export const EVENING_FLOOR_C = 22;

// "18:00" for 0, "20:00" for 2, "02:00" for 8.
export function clockAt(hours: number): string {
  const minutes = Math.round((STOP_HOUR + hours) * 60) % (24 * 60);
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

// The axis top: Dell's 35 °C line unless a curve goes past it.
export function eveningTop(curves: number[][]): number {
  const hottest = Math.max(...curves.flat());
  return Math.max(35, Math.ceil((hottest + 1) / 5) * 5);
}

export function eveningY(tempC: number, topC: number): number {
  return (
    PLOT.bottom -
    ((tempC - EVENING_FLOOR_C) / (topC - EVENING_FLOOR_C)) * (PLOT.bottom - PLOT.top)
  );
}

export function eveningLine(hours: number[], temps: number[], topC: number): string {
  const last = hours[hours.length - 1];
  return temps
    .map((t, i) => `${xAt(hours[i], last).toFixed(2)},${eveningY(t, topC).toFixed(2)}`)
    .join(" ");
}

// The lightest and the heaviest room in the band, by stored heat.
export function bandEnds(band: EveningBand[]): [EveningBand, EveningBand] {
  const sorted = [...band].sort((a, b) => a.capacityKjK - b.capacityKjK);
  return [sorted[0], sorted[sorted.length - 1]];
}

// The area between the idle curve in the lightest room and in the heaviest:
// out along one, back along the other.
export function bandArea(hours: number[], band: EveningBand[], topC: number): string {
  const [light, heavy] = bandEnds(band);
  const last = hours[hours.length - 1];
  const point = (i: number, t: number) =>
    `${xAt(hours[i], last).toFixed(2)},${eveningY(t, topC).toFixed(2)}`;
  const out = light.idleTempsC.map((t, i) => point(i, t));
  const back = heavy.idleTempsC.map((t, i) => point(i, t)).reverse();
  return [...out, ...back].join(" ");
}

// The gap the server does not explain: at the trace's own hour, from the idle
// server's curve up to the trace's temperature.
export interface Share {
  hours: number;
  serverC: number;
  traceC: number;
  gapK: number;
  serverK: number;
}

export function buildingShare(data: EveningResponse): Share {
  const idle = data.cases[0];
  return {
    hours: data.traceMinutes / 60,
    serverC: idle.tempAtTraceC,
    traceC: data.warmC,
    gapK: Math.max(0, data.warmC - idle.tempAtTraceC),
    serverK: idle.tempAtTraceC - data.startC,
  };
}

// "6.8 h (00:46)", "never". Past a full day the clock time would read as
// the same evening, so it is left off.
export function whenClock(hours: number | null): string {
  if (hours === null) return "never";
  if (hours >= 24) return `${hours.toFixed(1)} h`;
  if (hours < 1) return `${Math.round(hours * 60)} min (${clockAt(hours)})`;
  return `${hours.toFixed(1)} h (${clockAt(hours)})`;
}

// One sentence for the reader, every figure from the response.
export function headline(data: EveningResponse): string {
  const idle = data.cases[0];
  const share = buildingShare(data);
  const when = clockAt(share.hours);
  if (data.buildingShareW <= 0) {
    return (
      `Idle at ${idle.watts} W, the server alone would have this room at ` +
      `${data.warmC} °C by ${when}: in a room this light the building need add nothing.`
    );
  }
  return (
    `Idle at ${idle.watts} W, the server alone would have the room at ` +
    `${idle.tempAtTraceC.toFixed(1)} °C by ${when}, not ${data.warmC} °C. The other ` +
    `${share.gapK.toFixed(1)} K needs about ${Math.round(data.buildingShareW)} W from the building.`
  );
}
