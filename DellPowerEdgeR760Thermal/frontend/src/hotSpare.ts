import type { ConstantInfo, PsuStatus, ServerConfig, SimState } from "./types";

// PSU hot spare (DCI-065), the frontend's half. Everything here is pure:
// what each supply is doing on a tick, and the wall arithmetic the build
// panel and the instruments quote. The curve and both thresholds come from
// GET /api/constants; nothing is a second copy of an engine number.

export type Curve = [number, number][];

export interface PsuView {
  id: "psu-a" | "psu-b";
  name: string;
  status: PsuStatus | "absent";
  loadPct: number; // of this supply's own rating
}

export function hotSpareOn(config: ServerConfig): boolean {
  return config.psuMode === "hot-spare" && config.redundancy === "1+1" && config.psuCount === 2;
}

// A build whose three hot-spare settings are all at their defaults is sent
// without them, exactly as the backend writes it, so a shared-mode request
// is the same bytes it was before the settings existed.
export function normalizeConfig(config: ServerConfig): ServerConfig {
  const mode = config.psuMode ?? "shared";
  const primary = config.primaryPsu ?? "psu-a";
  const sleep = config.psuSleepW ?? 0;
  const { psuMode: _m, primaryPsu: _p, psuSleepW: _s, ...rest } = config;
  if (mode === "shared" && primary === "psu-a" && sleep === 0) return rest;
  return { ...rest, psuMode: mode, primaryPsu: primary, psuSleepW: sleep };
}

// What the two supplies are doing on this tick. A hot-spare trace says so
// itself. A shared-mode trace carries one load figure and a count of live
// supplies; its kill-psu event names no supply, so the map shows PSU 2 as
// the one that failed.
export function psuViews(state: SimState | null, config: ServerConfig): PsuView[] {
  const ids = ["psu-a", "psu-b"] as const;
  return ids.map((id, i) => {
    const name = `PSU ${i + 1}`;
    if (i >= config.psuCount) return { id, name, status: "absent", loadPct: 0 };
    if (!state) return { id, name, status: "off", loadPct: 0 };
    if (state.psuStatus && state.psuLoadsPct) {
      return { id, name, status: state.psuStatus[i], loadPct: state.psuLoadsPct[i] };
    }
    const failed = i >= state.alivePsus;
    if (failed) return { id, name, status: "failed", loadPct: 0 };
    if (!state.poweredOn) return { id, name, status: "off", loadPct: 0 };
    return { id, name, status: "active", loadPct: state.psuLoadPct };
  });
}

export function psuText(v: PsuView): string {
  switch (v.status) {
    case "active":
      return `${v.name} carries ${v.loadPct.toFixed(0)}% of its rating`;
    case "asleep":
      return `${v.name} is asleep (hot spare)`;
    case "failed":
      return `${v.name} has failed`;
    case "off":
      return `${v.name} is off`;
    default:
      return `${v.name} is not fitted`;
  }
}

// Piecewise-linear efficiency, the engine's psu_efficiency().
export function psuEfficiency(curve: Curve, loadFraction: number): number {
  if (loadFraction <= curve[0][0]) return curve[0][1];
  for (let i = 1; i < curve.length; i++) {
    const [x0, y0] = curve[i - 1];
    const [x1, y1] = curve[i];
    if (loadFraction <= x1) return y0 + ((loadFraction - x0) / (x1 - x0)) * (y1 - y0);
  }
  return curve[curve.length - 1][1];
}

// Wall watts of a healthy pair: sharing, or one asleep under hot spare.
export function pairWallW(curve: Curve, dcW: number, capW: number, asleep: boolean, sleepW = 0): number {
  const cap = Math.max(capW, 1);
  if (asleep) return dcW / psuEfficiency(curve, Math.min(dcW / cap, 1.2)) + sleepW;
  return dcW / psuEfficiency(curve, Math.min(dcW / (2 * cap), 1.2));
}

export function savingW(curve: Curve, dcW: number, capW: number, sleepW = 0): number {
  return pairWallW(curve, dcW, capW, false) - pairWallW(curve, dcW, capW, true, sleepW);
}

// The lightest whole-watt DC load at which the sleeper's draw is covered by
// the saving; the wake load if no load covers it. The engine's
// hot_spare_break_even_w().
export function breakEvenW(curve: Curve, capW: number, sleepW: number, wakeFraction: number): number {
  if (sleepW <= 0) return 0;
  const top = Math.floor(wakeFraction * capW);
  for (let dc = 1; dc <= top; dc++) {
    if (savingW(curve, dc, capW, sleepW) >= 0) return dc;
  }
  return top;
}

export interface HotSpareReadout {
  wakeW: number; // DC load above which the sleeper wakes
  sleepW: number; // DC load below which one sleeps again
  breakEvenW: number;
  neverPays: boolean; // the sleep draw is never covered below the wake load
  asleep: boolean;
  savedNowW: number; // against sharing at this tick's DC load; 0 when both are awake
  state: string;
}

export function hotSpareReadout(
  state: SimState | null,
  config: ServerConfig,
  constants: Record<string, ConstantInfo> | null,
  curve: Curve | null,
): HotSpareReadout | null {
  const wake = constants?.psu_hot_spare_wake_fraction?.value;
  const sleep = constants?.psu_hot_spare_sleep_fraction?.value;
  if (!hotSpareOn(config) || wake == null || sleep == null || !curve) return null;
  const cap = config.psuCapacityW;
  const draw = config.psuSleepW ?? 0;
  const be = breakEvenW(curve, cap, draw, wake);
  const views = psuViews(state, config);
  const sleeper = views.find((v) => v.status === "asleep");
  const failed = views.find((v) => v.status === "failed");
  const asleep = !!sleeper;
  const wakeW = wake * cap;
  const sleepAtW = 2 * sleep * cap;
  return {
    wakeW,
    sleepW: sleepAtW,
    breakEvenW: be,
    neverPays: draw > 0 && be >= Math.floor(wakeW) && savingW(curve, be, cap, draw) < 0,
    asleep,
    savedNowW: asleep && state ? savingW(curve, state.dcPowerW, cap, draw) : 0,
    state: !state || !state.poweredOn
      ? "off"
      : failed
        ? `${failed.name} failed · no spare`
        : sleeper
          ? `${sleeper.name} asleep · wakes above ${wakeW.toFixed(0)} W`
          : `both awake · one sleeps below ${sleepAtW.toFixed(0)} W`,
  };
}
