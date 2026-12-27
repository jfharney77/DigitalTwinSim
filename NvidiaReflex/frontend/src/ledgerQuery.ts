// Pure helpers for the monitor and mouse what-if (GET /api/ledger). No React,
// no DOM; tested in ledgerQuery.test.ts.

export const DEFAULT_MONITOR = "constant";
export const DEFAULT_MOUSE_RATE_HZ = 1000;

// The rates the hosted build has snapshots for (frontend/static.json), plus
// the default. Dell lists 1, 4 and 8 kHz for its Alienware Pro mouse.
export const MOUSE_RATES_HZ = [1000, 4000, 8000];

/** Query string to append after `?level=`: nothing for the defaults, so the
 * default request stays the one the snapshot was written for. */
export function ledgerQuery(monitor: string, mouseRateHz: number): string {
  let q = "";
  if (monitor !== DEFAULT_MONITOR) q += `&monitor=${encodeURIComponent(monitor)}`;
  if (mouseRateHz !== DEFAULT_MOUSE_RATE_HZ) q += `&mouseRateHz=${mouseRateHz}`;
  return q;
}

export function isDefault(monitor: string, mouseRateHz: number): boolean {
  return monitor === DEFAULT_MONITOR && mouseRateHz === DEFAULT_MOUSE_RATE_HZ;
}

/** A signed change in milliseconds, as a reader says it. */
export function changeText(ms: number): string {
  if (Math.abs(ms) < 0.0005) return "no change";
  const abs = Math.abs(ms).toFixed(3);
  return ms < 0 ? `${abs} ms sooner` : `${abs} ms later`;
}

export function rateLabel(hz: number): string {
  return `${hz.toLocaleString("en-US")} Hz`;
}

/** The two lines drawn under the scanout box, or null for the trace's own
 * constant (the map is then drawn as it always was). */
export function scanoutCaption(
  monitor: { id: string; scanoutMs: number } | null,
): [string, string] | null {
  if (!monitor || monitor.id === DEFAULT_MONITOR) return null;
  return [`${monitor.scanoutMs.toFixed(3)} ms`, "this monitor"];
}
