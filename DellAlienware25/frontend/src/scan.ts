// Pure helpers for the two marks DCI-337 adds to the map: the pixel-clock
// gauge under the cable in use and the scan line on the panel. No React, no
// DOM; unit-tested in test/scan.test.ts.

export interface GaugeInput {
  input: "none" | "displayport" | "hdmi";
  portCeilingMhz: number;
  requestedClockMhz: number;
  requestedUsePct: number;
  refreshHzDelivered: number;
  pixelClockMhz: number;
  linkUsePct: number;
  streamGbps: number;
  linkGbps: number;
}

export interface Gauge {
  /** Which cable region carries the gauge. */
  cable: "cable-hdmi" | "cable-dp";
  /** 0..1 of the bar to fill. A refused request fills it. */
  fraction: number;
  refused: boolean;
  /** Under the bar. */
  text: string;
  /** For a screen reader. */
  spoken: string;
}

const fmt = (n: number, digits: number) => n.toFixed(digits);

/** A share of the port to one decimal, except just under 100, where one
 * decimal would round a fit up to "100.0". */
export function fmtPct(pct: number): string {
  return pct >= 99.95 && pct < 100 ? pct.toFixed(2) : pct.toFixed(1);
}

/** The gauge for a trace state, or null when no cable is in or nothing is asked. */
export function gauge(s: GaugeInput): Gauge | null {
  if (s.input === "none") return null;
  const cable = s.input === "hdmi" ? "cable-hdmi" : "cable-dp";
  if (s.refreshHzDelivered > 0) {
    const text =
      s.input === "displayport"
        ? `${fmt(s.streamGbps, 2)} of ${fmt(s.linkGbps, 2)} Gb/s`
        : `${fmt(s.pixelClockMhz, 2)} of ${fmt(s.portCeilingMhz, 0)} MHz`;
    return {
      cable,
      fraction: Math.min(1, s.linkUsePct / 100),
      refused: false,
      text,
      spoken: `Pixel clock ${fmt(s.pixelClockMhz, 2)} megahertz, ${fmtPct(s.linkUsePct)} percent of the port. ${text}.`,
    };
  }
  if (s.requestedClockMhz > 0) {
    const text = `${fmt(s.requestedClockMhz, 2)} MHz asked, ${fmt(s.portCeilingMhz, 0)} carried`;
    return {
      cable,
      fraction: 1,
      refused: s.requestedUsePct > 100,
      text,
      spoken: `Asked for a ${fmt(s.requestedClockMhz, 2)} megahertz pixel clock, ${fmtPct(s.requestedUsePct)} percent of the port. Refused.`,
    };
  }
  return {
    cable,
    fraction: 0,
    refused: false,
    text: `ceiling ${fmt(s.portCeilingMhz, 0)} MHz`,
    spoken: `Nothing sent yet. The port carries a pixel clock up to ${fmt(s.portCeilingMhz, 0)} megahertz.`,
  };
}

/** The scan is far too fast to see, so the line is slowed by this factor:
 * one millisecond of scan is drawn as one second. */
export const SCAN_SLOWDOWN = 1000;

/** Seconds the drawn line takes to cross the panel, top to bottom. */
export function scanSeconds(activeScanMs: number, slowdown: number = SCAN_SLOWDOWN): number {
  return activeScanMs > 0 ? (activeScanMs * slowdown) / 1000 : 0;
}

export function scanText(s: { refreshHzDelivered: number; midScreenMs: number }): string {
  return s.refreshHzDelivered > 0
    ? `top half drawn in ${fmt(s.midScreenMs, 3)} ms`
    : "no picture";
}

export function scanSpoken(s: {
  refreshHzDelivered: number;
  midScreenMs: number;
  lineTimeUs: number;
}): string {
  return s.refreshHzDelivered > 0
    ? `The panel is drawn top to bottom at ${s.refreshHzDelivered} hertz, one line every ${fmt(s.lineTimeUs, 3)} microseconds. The top half is drawn in ${fmt(s.midScreenMs, 3)} milliseconds. An estimate.`
    : "The panel shows no picture.";
}
