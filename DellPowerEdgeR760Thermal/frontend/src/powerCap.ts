import type { SimEvent, SimState } from "./types";

// The power cap (TI-104), the frontend's half. Pure: the engine does the
// capping; this only says which cap is in force and lays a tick's wall
// watts out as the bar "what the cap is spent on".

export const CAP_MIN_W = 300;
export const CAP_MAX_W = 2500;
export const CAP_STEP_W = 50;
export const CAP_DEFAULT_W = 1200;

// The cap in force at time t: the scenario's starting cap, then any
// set-power-cap events up to t (a missing or zero value removes it).
export function capAt(start: number | null, events: SimEvent[], t: number): number | null {
  return [...events]
    .filter((e) => e.action === "set-power-cap" && e.atS <= t)
    .sort((a, b) => a.atS - b.atS)
    .reduce<number | null>((_, e) => (e.value ? e.value : null), start);
}

export interface CapSegment {
  id: "cpu" | "gpu" | "fans" | "rest" | "loss" | "unused";
  label: string;
  watts: number;
  share: number; // of the bar, 0 to 1
}

export interface CapBudget {
  capW: number;
  wallW: number;
  overW: number; // wall watts above the cap, 0 when within it
  segments: CapSegment[];
  capAtShare: number; // where the cap falls on the bar (1 unless over)
}

// The bar is as long as the larger of the cap and the wall draw, so an
// excess sticks out past the cap mark. PSU loss is wall minus DC.
export function capBudget(state: SimState | null): CapBudget | null {
  if (!state || state.powerCapW == null) return null;
  const capW = state.powerCapW;
  const wallW = state.acPowerW;
  const total = Math.max(capW, wallW, 1);
  const parts: [CapSegment["id"], string, number][] = [
    ["cpu", "processors", state.cpuPowerW],
    ["gpu", "GPUs", state.gpuPowerW],
    ["fans", "fans", state.fanPowerW],
    ["rest", "drives, memory, cards, board",
      state.drivePowerW + state.dimmPowerW + state.ioPowerW + state.platformPowerW],
    ["loss", "power supply loss", Math.max(0, wallW - state.dcPowerW)],
    ["unused", "unused", Math.max(0, capW - wallW)],
  ];
  return {
    capW,
    wallW,
    overW: Math.max(0, wallW - capW),
    capAtShare: capW / total,
    segments: parts
      .filter(([, , watts]) => watts > 0)
      .map(([id, label, watts]) => ({ id, label, watts, share: watts / total })),
  };
}
