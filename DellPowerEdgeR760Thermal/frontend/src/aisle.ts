import type { Environment, SimState } from "./types";

// Contained cold aisle (DCI-078), the frontend's half. Pure: the request
// normalisation and the words the instruments put next to the numbers. The
// balance itself is solved in the backend (twinkit/aisle.py); nothing here
// recomputes a number the engine reports.

export const AISLE_DEFAULTS = { rowServers: 20, supplyRatio: 1.0, leakAreaM2: 0.03 };

export function aisleOn(env: Environment): boolean {
  return env.recirculationMode === "aisle";
}

// An environment whose four aisle settings are all at their defaults is
// sent without them, exactly as the backend writes it, so a fixed-mode
// request is the same bytes it was before the settings existed.
export function normalizeEnvironment(env: Environment): Environment {
  const mode = env.recirculationMode ?? "fixed";
  const rows = env.rowServers ?? AISLE_DEFAULTS.rowServers;
  const ratio = env.supplyRatio ?? AISLE_DEFAULTS.supplyRatio;
  const leak = env.leakAreaM2 ?? AISLE_DEFAULTS.leakAreaM2;
  const {
    recirculationMode: _m, rowServers: _r, supplyRatio: _s, leakAreaM2: _l, ...rest
  } = env;
  if (
    mode === "fixed" && rows === AISLE_DEFAULTS.rowServers
    && ratio === AISLE_DEFAULTS.supplyRatio && leak === AISLE_DEFAULTS.leakAreaM2
  ) return rest;
  return { ...rest, recirculationMode: mode, rowServers: rows, supplyRatio: ratio, leakAreaM2: leak };
}

export interface AisleReadout {
  pressurePa: number;
  recircPct: number;
  state: "starved" | "pressurised" | "balanced";
  // What leaks, as a share of the supply: exhaust coming in, or cold air
  // going out unused.
  leakText: string;
  bistable: boolean;
}

export function aisleReadout(s: SimState | null): AisleReadout | null {
  if (!s || s.aislePressurePa == null) return null;
  const p = s.aislePressurePa;
  const supply = s.aisleSupplyM3S ?? 0;
  const recirc = s.recircM3S ?? 0;
  const bypass = s.bypassM3S ?? 0;
  const state = recirc > 0 ? "starved" : bypass > 0 ? "pressurised" : "balanced";
  const share = (q: number) => (supply > 0 ? `${((100 * q) / supply).toFixed(0)}% of the supply` : "");
  const leakText =
    state === "starved"
      ? `${recirc.toFixed(3)} m³/s of exhaust coming in (${share(recirc)})`
      : state === "pressurised"
        ? `${bypass.toFixed(3)} m³/s bypassing the servers (${share(bypass)})`
        : "no leak";
  return {
    pressurePa: p,
    recircPct: s.recircPct ?? 0,
    state,
    leakText,
    bistable: s.aisleBistable ?? false,
  };
}
