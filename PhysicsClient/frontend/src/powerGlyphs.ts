// DCI-101: where the watts come from and go, as geometry with no React in it,
// so it runs under `node --test` (frontend/test/powerGlyphs.test.ts).
//
// Three things are drawn on the device map from these helpers: the supply bar
// (sources under loads, one watt scale), a watt figure in each engine zone,
// and the PL2 boost window on the CPU. Band widths and the minimum-width rule
// come from twin-ui's ledger layout, the same module the other ledgers use.
import { layoutLedger } from "../../../packages/twin-ui/src/components/ledgerflow/layout.ts";
import type { LedgerLayout, LedgerRow } from "../../../packages/twin-ui/src/components/ledgerflow/layout.ts";
import type { DeviceConfig, SimEvent, SimState } from "./types.ts";

export type SupplyState = Pick<
  SimState,
  | "cpuPowerW" | "gpuPowerW" | "npuPowerW" | "basePowerW" | "fanPowerW"
  | "systemPowerW" | "acInputW" | "batteryDischargeW" | "chargeW" | "psuEfficiency"
  | "poweredOn" | "panelPowerW"
>;
export type BoostState = Pick<SimState, "boostLeftS" | "plState" | "cpuPowerW" | "poweredOn">;

export type SourceId = "charger" | "psu" | "battery";
export type SinkId = "base" | "panel" | "fans" | "cpu" | "npu" | "gpu" | "charge";

export const SOURCE_LABEL: Record<SourceId, string> = {
  charger: "Charger",
  psu: "PSU",
  battery: "Battery",
};
export const SINK_LABEL: Record<SinkId, string> = {
  base: "Base",
  panel: "Panel",
  fans: "Fans",
  cpu: "CPU",
  npu: "NPU",
  gpu: "GPU",
  charge: "Charging",
};

/** The words drawn beside the battery's segment when it discharges on AC. */
export const BATTERY_HELPING = "battery helping the charger";

export type Side = { id: string; watts: number };

/**
 * The two sides of the identity, each read from its own fields of the tick:
 * DC from the wall (AC in × conversion efficiency) plus battery discharge on
 * one side; the five loads plus charge power on the other. Nothing here makes
 * them agree; the engine does.
 */
export function supplySides(state: SupplyState, desktop: boolean): { sources: Side[]; sinks: Side[] } {
  // A machine reported off draws an empty bar. That includes the one tick on
  // which it shuts down: the engine reports that tick's base power as 0 while
  // its system power still counts it, so the tick's loads would not sum.
  if (!state.poweredOn) return { sources: [], sinks: [] };
  return {
    sources: [
      { id: desktop ? "psu" : "charger", watts: state.acInputW * state.psuEfficiency },
      { id: "battery", watts: state.batteryDischargeW },
    ],
    // The order is the order the wall's watts are assigned in the drawing:
    // the always-on loads first and the GPU last, so that when the charger
    // falls short the battery's share lands on the GPU, the load that caused
    // it. Electrically it is one rail; the assignment is a way of drawing.
    sinks: [
      { id: "base", watts: state.basePowerW },
      // A built-in panel (all-in-one), absent everywhere else.
      ...(state.panelPowerW == null ? [] : [{ id: "panel", watts: state.panelPowerW }]),
      { id: "fans", watts: state.fanPowerW },
      { id: "cpu", watts: state.cpuPowerW },
      { id: "npu", watts: state.npuPowerW },
      { id: "gpu", watts: state.gpuPowerW },
      { id: "charge", watts: state.chargeW },
    ],
  };
}

export function sideTotal(side: readonly Side[]): number {
  return side.reduce((sum, s) => sum + Math.max(0, s.watts), 0);
}

/**
 * The supply as ledger rows `{from, to, value}`: each source's watts handed
 * to the sinks in order, the next source taking over where the last ran out.
 */
export function supplyRows(state: SupplyState, desktop = false): LedgerRow[] {
  const { sources, sinks } = supplySides(state, desktop);
  const rows: LedgerRow[] = [];
  const need = sinks.map((s) => Math.max(0, s.watts));
  let k = 0;
  for (const src of sources) {
    let left = Math.max(0, src.watts);
    while (left > 1e-9 && k < sinks.length) {
      const take = Math.min(left, need[k]);
      if (take > 1e-9) rows.push({ from: src.id, to: sinks[k].id, value: take, unit: "W" });
      left -= take;
      need[k] -= take;
      if (need[k] <= 1e-9) k++;
    }
  }
  return rows;
}

/** True only when the pack is discharging with the wall connected. */
export function batteryHelping(state: Pick<SimState, "acInputW" | "batteryDischargeW">): boolean {
  return state.acInputW > 0 && state.batteryDischargeW > 0;
}

/** The rating the wall source is sold at: the PSU's on a tower, else the charger in use at time t. */
export function ratingAt(config: DeviceConfig, events: readonly SimEvent[], t: number): number {
  if (config.formFactor !== "laptop") return config.psuCapacityW;
  let rating = config.chargerW;
  for (const e of [...events].sort((a, b) => a.atS - b.atS)) {
    if (e.atS <= t && e.action === "set-charger" && e.value != null) rating = e.value;
  }
  return rating;
}

/**
 * The bar's full-width value, fixed for a whole trace so the bar does not
 * rescale during playback: the largest rating in use, or the largest total
 * either side reaches if the load goes past it.
 */
export function supplyDomain(trace: readonly SupplyState[], desktop: boolean, ratings: readonly number[]): number {
  let max = Math.max(1, ...ratings);
  for (const s of trace) {
    const { sources, sinks } = supplySides(s, desktop);
    max = Math.max(max, sideTotal(sources), sideTotal(sinks));
  }
  return max;
}

/** No segment above zero is drawn narrower than this, in map units. */
export const MIN_SEGMENT = 0.3;

/**
 * The bar's geometry: `sources` and `sinks` are segments along the bar (a
 * node's `y` is its left edge, `height` its length), `bands` the pieces of
 * each sink by the source that pays for them (`y1` left edge, `width` length).
 */
export function supplyLayout(state: SupplyState, desktop: boolean, domainW: number, widthUnits: number): LedgerLayout {
  return layoutLedger(supplyRows(state, desktop), widthUnits / Math.max(domainW, 1e-9), {
    nodeGap: 0,
    minBand: MIN_SEGMENT,
  });
}

/** Fraction of the PL2 window left, in [0, 1]. */
export function boostFraction(state: Pick<SimState, "boostLeftS">, windowS: number): number {
  if (!(windowS > 0)) return 0;
  return Math.max(0, Math.min(1, state.boostLeftS / windowS));
}

/** "88 W", whole watts; "—" for an engine the device does not have. */
export function engineLabel(watts: number | null | undefined): string {
  if (watts == null || !Number.isFinite(watts)) return "—";
  return `${Math.round(watts)} W`;
}

export function stepLabel(step: { from: number; to: number }): string {
  return `${Math.round(step.from)} → ${Math.round(step.to)} W`;
}

/** How many ticks the CPU label keeps showing the step after the window empties. */
export const STEP_TICKS = 3;

/**
 * The CPU's watts either side of the tick the boost window emptied, if that
 * tick is this one or one of the two before it; otherwise null.
 */
export function cpuStep(trace: readonly BoostState[], i: number): { from: number; to: number } | null {
  for (let j = i; j > i - STEP_TICKS && j >= 1; j--) {
    const cur = trace[j];
    const prev = trace[j - 1];
    if (!cur || !prev) continue;
    if (cur.poweredOn && prev.boostLeftS > 0 && cur.boostLeftS === 0) {
      return { from: prev.cpuPowerW, to: cur.cpuPowerW };
    }
  }
  return null;
}

/** Is the window being spent on this tick (not merely armed)? */
export function boostDraining(trace: readonly BoostState[], i: number): boolean {
  const cur = trace[i];
  if (!cur || !cur.poweredOn || cur.boostLeftS <= 0) return false;
  if (cur.plState === "pl2-boost") return true;
  const next = trace[i + 1];
  return !!next && next.boostLeftS < cur.boostLeftS;
}

/** The words beside the boost bar: plain at levels 1 to 2, the countdown from 3 up. */
export function boostCaption(level: number, leftS: number, draining: boolean): string {
  if (level <= 2) return "PL2 window";
  if (!draining) return "PL2 window ready";
  return `PL2 → PL1 in ${Math.ceil(leftS)} s`;
}

/** Everything DeviceView needs beyond the tick itself. */
export type PowerGlyphs = {
  desktop: boolean;
  /** The wall source's rating now, W. */
  ratingW: number;
  /** The bar's full-width value, W. */
  domainW: number;
  boostWindowS: number;
  draining: boolean;
  cpuStep: { from: number; to: number } | null;
  hasGpu: boolean;
  hasNpu: boolean;
  level: number;
};

/** The bar's scale for one run: every rating the run uses, and its largest total. */
export function traceDomain(config: DeviceConfig, events: readonly SimEvent[], trace: readonly SupplyState[]): number {
  const ratings = [
    ratingAt(config, events, -1),
    ...events.map((e) => ratingAt(config, events, e.atS)),
  ];
  return supplyDomain(trace, config.formFactor !== "laptop", ratings);
}

export function powerGlyphs(
  config: DeviceConfig,
  events: readonly SimEvent[],
  trace: readonly SimState[],
  i: number,
  boostWindowS: number,
  level: number,
  domainW: number = traceDomain(config, events, trace),
): PowerGlyphs {
  return {
    desktop: config.formFactor !== "laptop",
    ratingW: ratingAt(config, events, trace[i]?.t ?? 0),
    domainW,
    boostWindowS,
    draining: boostDraining(trace, i),
    cpuStep: cpuStep(trace, i),
    hasGpu: config.gpuTgpW > 0,
    hasNpu: config.npu,
    level,
  };
}
