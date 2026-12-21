// Pure helpers for the per-pin current panel (DCI-364). Everything here
// reads the API's sharing rows (PowerResponse.sharing, computed by
// backend/app/engine.py: sharing_table): the amps on each pin are the
// engine's, never recomputed. The only arithmetic added is drawing
// arithmetic: a bar's share of the scale, and each wire's heating relative
// to the even share, (amps / even amps) squared, which assumes all six
// wires have the same resistance.

export interface SharingLike {
  id: string;
  connectorWatts: number;
  connectorAmps: number;
  pinAmps: number[];
  pinRatingAmps: number;
}

// The bars' full scale. The uneven row's 19.85 A fits under it.
export const BAR_SCALE_AMPS = 20;

export interface PinBar {
  pin: number; // 1-based
  amps: number;
  fraction: number; // of the scale, 0..1
  over: boolean; // above the pin rating
}

export function pinBars(
  row: SharingLike,
  rating: number = row.pinRatingAmps,
  scale: number = BAR_SCALE_AMPS,
): PinBar[] {
  return row.pinAmps.map((amps, i) => ({
    pin: i + 1,
    amps,
    fraction: Math.max(0, Math.min(1, amps / scale)),
    over: amps > rating,
  }));
}

export function ratingFraction(rating: number, scale: number = BAR_SCALE_AMPS): number {
  return Math.max(0, Math.min(1, rating / scale));
}

// The even share, read from the row whose pins all carry the same current.
export function evenShareAmps(rows: SharingLike[]): number | null {
  const even = rows.find((r) => r.pinAmps.length > 0 && r.pinAmps.every((a) => a === r.pinAmps[0]));
  return even ? even.pinAmps[0] : null;
}

// Each wire's I-squared heating as a multiple of the even share's.
export function wireTint(row: SharingLike, evenAmps: number): number[] {
  if (!(evenAmps > 0)) return row.pinAmps.map(() => 0);
  return row.pinAmps.map((a) => (a / evenAmps) ** 2);
}

// The six wires' heating together, as a multiple of the even total.
export function totalWireHeat(row: SharingLike, evenAmps: number): number {
  const tint = wireTint(row, evenAmps);
  return tint.length ? tint.reduce((s, x) => s + x, 0) / tint.length : 0;
}

// How a wire is drawn for its heat: `hot` is how far towards the error
// colour (0 at the even share or below, 1 at six times it or more) and
// `strength` its opacity (faint when it carries almost nothing).
export function wireLook(heat: number): { hot: number; strength: number } {
  const clamp = (x: number) => Math.max(0, Math.min(1, x));
  return { hot: clamp((heat - 1) / 5), strength: 0.3 + 0.7 * clamp(heat) };
}

// What the card's one measurement shows: the sum, after the pins join.
export function cardReading(row: SharingLike): number {
  return row.connectorAmps;
}

// Whether the trace's step carries the load the sharing rows describe.
//   empty   nothing flows through the connector yet
//   partial current flows, but less than the rows' full load
//   full    the step's connector watts are the rows'
export type PanelMode = "empty" | "partial" | "full";

export function panelMode(stepConnectorWatts: number | null | undefined, row: SharingLike): PanelMode {
  if (!stepConnectorWatts || stepConnectorWatts <= 0) return "empty";
  return stepConnectorWatts === row.connectorWatts ? "full" : "partial";
}

const amps2 = (a: number) => a.toFixed(2);

export function barLabel(bar: PinBar, rating: number): string {
  return `pin ${bar.pin}, ${amps2(bar.amps)} amps, rating ${rating} amps${bar.over ? ", over the rating" : ""}`;
}

export function heatLabel(heat: number): string {
  return heat >= 0.95 ? `${heat.toFixed(1)}×` : `${heat.toFixed(2)}×`;
}

// One sentence for the whole picture, for a screen reader.
export function panelSummary(row: SharingLike, evenAmps: number, mode: PanelMode): string {
  if (mode === "empty") {
    return "No current flows through the connector at this step, so the six bars are empty.";
  }
  const bars = pinBars(row);
  const over = bars.filter((b) => b.over).length;
  return (
    `At full load the six 12 volt pins carry ${row.pinAmps.map(amps2).join(", ")} amps against a ` +
    `rating of ${row.pinRatingAmps} amps each; ${over} of ${bars.length} are over it. ` +
    `The card reads ${amps2(cardReading(row))} amps in total. ` +
    `The wires together make ${totalWireHeat(row, evenAmps).toFixed(1)} times the heat of an even share.`
  );
}
