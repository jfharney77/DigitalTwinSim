// Device-class rows (DCI-317, DCI-292, DCI-287): the wording and geometry for
// what three added products put on the page. Pure, so `npm test` runs it
// without a DOM. The physics is the engine's (backend/app/engine.py); this
// file only words and places numbers the trace and GET /api/devices carry.
import type { ConfigPreset, DeviceConfig, DeviceSheet, Posture, SimState } from "./types.ts";

/** A config that carries its own device figures, so the tier menus do not apply to it. */
export function isDeviceRow(c: DeviceConfig): boolean {
  return (
    c.restW != null || c.chassisBudgetW != null || c.shellAreaMm2 != null ||
    c.gpuCores != null || c.sinkMinW != null || c.sinkMaxW != null || !!c.convertible ||
    c.chargeCurve != null || c.adapterId != null ||
    // A tower on a small internal supply of a stated class (DCI-297). "gold" is
    // the ordinary tower's own opt-in (DCI-275), not a product.
    (c.formFactor === "desktop" && c.psuClass != null && c.psuClass !== "gold")
  );
}

const DEVICE_KEYS: (keyof DeviceConfig)[] = [
  "cpuPl1W", "batteryWh", "restW", "chassisBudgetW", "convertible", "shellAreaMm2",
  "sinkMinW", "sinkMaxW", "chargeCurve", "adapterId", "formFactor",
];

/** The same machine, whatever its charger, GPU option or dials. */
export function sameDevice(a: DeviceConfig, b: DeviceConfig): boolean {
  return DEVICE_KEYS.every((k) => (a[k] ?? null) === (b[k] ?? null));
}

/** The sheet for the build on screen, if it is one of the sheet's presets. */
export function sheetFor(
  config: DeviceConfig, sheets: DeviceSheet[], presets: ConfigPreset[],
): DeviceSheet | null {
  if (!isDeviceRow(config)) return null;
  for (const s of sheets) {
    const own = presets.filter((p) => s.presetIds.includes(p.id));
    if (own.some((p) => sameDevice(p.config, config))) return s;
  }
  return null;
}

export const POSTURE_ORDER: Posture[] = ["desk", "tent", "stand", "tablet-held", "tablet-flat", "lap"];

export const POSTURE_LABEL: Record<Posture, string> = {
  "desk": "On a desk",
  "tent": "Tent",
  "stand": "Stand",
  "tablet-held": "Tablet, held",
  "tablet-flat": "Tablet, flat",
  "lap": "On a lap",
};

const LIMIT_PHRASE: Record<string, string> = {
  "off": "the machine is off",
  "skin-cap": "the skin cap",
  "junction": "the processor's temperature limit",
  "adapter": "the adapter",
  "posture-budget": "the posture's budget",
  "chassis-budget": "the chassis budget",
  "turbo": "the turbo limit, for the burst",
  "base-power": "the processor's base power",
  "workload": "the workload, which asks for less than any limit",
};

/** What holds the processor now, in words. Null outside a posture run. */
export function governingPhrase(s: SimState | null): string | null {
  if (!s || s.governingLimit == null) return null;
  return LIMIT_PHRASE[s.governingLimit] ?? s.governingLimit;
}

/** One line for the posture readout: watts, the limit, and what is under the hands. */
export function postureLine(s: SimState | null): string | null {
  if (!s || s.posture == null || s.postureBudgetW == null) return null;
  const limit = governingPhrase(s);
  const touch = s.touchedMaterial
    ? `${s.touchedMaterial} against the skin`
    : s.posture === "desk"
      ? "palm rest material not stated"
      : "nothing held for long";
  return `${POSTURE_LABEL[s.posture]}: processor ${s.cpuPowerW.toFixed(2)} W of a ${s.postureBudgetW.toFixed(2)} W budget, held by ${limit}; ${touch}`;
}

/** How far ahead B's render rate is of A's, as "1.17×". Null when either is not rendering. */
export function renderLead(a: SimState | null, b: SimState | null): string | null {
  const ra = a?.renderRatePct;
  const rb = b?.renderRatePct;
  if (ra == null || rb == null || ra <= 0 || rb <= 0) return null;
  return `${(rb / ra).toFixed(2)}×`;
}

/** One line for a GPU with a core count: its watts, the clock they allow, the rate. */
export function clockLine(s: SimState | null, cores: number | null | undefined): string | null {
  if (!s || cores == null || s.gpuClockPct == null || s.renderRatePct == null) return null;
  const held = s.gpuClockPct < 99.95 ? "held below its clock ceiling by power" : "at its clock ceiling";
  return `${cores.toLocaleString("en-US")} cores at ${s.gpuPowerW.toFixed(0)} W: clock ${s.gpuClockPct.toFixed(0)}% of the ceiling (${held}), render rate ${s.renderRatePct.toFixed(1)}`;
}

/** What the laptop takes from a charger: nothing under the floor, no more than the ceiling. */
export function takenW(chargerW: number, minW: number | null | undefined, maxW: number | null | undefined): number {
  if (minW != null && chargerW < minW) return 0;
  if (maxW != null && chargerW > maxW) return maxW;
  return chargerW;
}

export interface WindowBar {
  scaleW: number;                 // the watts the bar's full width stands for
  band: { x: number; w: number }; // the charging window
  charger: { x: number; w: number }; // 0 to the charger's rating
  taken: { x: number; w: number };   // what the laptop takes of it
  systemX: number;                // the system draw, a tick
  note: string;
}

/**
 * The charging-window bar: 0 to the charger's rating, the window shaded, the
 * part the laptop takes filled, and the system draw as a tick. Coordinates
 * are in the caller's width.
 */
export function windowBar(
  chargerW: number, minW: number, maxW: number, systemW: number, width: number,
): WindowBar {
  const scaleW = Math.max(chargerW, maxW, systemW) * 1.08;
  const x = (w: number) => (w / scaleW) * width;
  const took = takenW(chargerW, minW, maxW);
  const spare = took - systemW;
  const note = took === 0
    ? `${chargerW} W is under the ${minW} W floor: the model takes nothing from it, and the pack carries ${systemW.toFixed(0)} W`
    : took < chargerW
      ? `the laptop takes ${took} W of the ${chargerW} W; ${spare >= 0 ? `${spare.toFixed(0)} W is left for the pack` : `the pack supplies ${(-spare).toFixed(0)} W`}`
      : `all ${chargerW} W is used; ${spare >= 0 ? `${spare.toFixed(0)} W is left for the pack` : `the pack supplies ${(-spare).toFixed(0)} W`}`;
  return {
    scaleW,
    band: { x: x(minW), w: x(maxW) - x(minW) },
    charger: { x: 0, w: x(chargerW) },
    taken: { x: 0, w: x(took) },
    systemX: x(systemW),
    note,
  };
}

/** Minutes as "1 h 48 min" or "52 min"; a dash when the pack does not gain. */
export function minutesLabel(m: number | null): string {
  if (m == null) return "does not charge";
  const r = Math.round(m);
  return r >= 60 ? `${Math.floor(r / 60)} h ${String(r % 60).padStart(2, "0")} min` : `${r} min`;
}

/** A fact's value with its unit, money and counts written the usual way. */
export function factValue(value: number | string, unit: string): string {
  if (typeof value === "string") return value;
  if (unit === "USD") return `$${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  if (unit === "GBP") return `£${value.toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  return `${value.toLocaleString("en-US")} ${unit}`.trim();
}

/** Where a fact came from, in a word, for the visible column. */
export function factOrigin(source: string, estimated: boolean): string {
  if (estimated) return "estimate";
  if (source.startsWith("quoted, not re-read")) return "quoted, not re-read";
  if (source.startsWith("Intel")) return "Intel";
  if (source.startsWith("NVIDIA")) return "NVIDIA";
  if (source.startsWith("dell.com UK")) return "dell.com (UK)";
  if (source.startsWith("dell.com")) return "dell.com";
  return "source";
}

// --- DCI-305, DCI-282, DCI-297 -------------------------------------------------

const STAGE_PHRASE: Record<string, string> = {
  cc: "constant rate, below the knee",
  cv: "tapering, above the knee",
  done: "full: charging has ended",
  idle: "not charging",
};

/** What the pack is taking and as what multiple of its capacity. Null off the curve. */
export function chargeLine(state: SimState | null, batteryWh: number, healthPct: number): string | null {
  if (!state || state.chargeStage == null) return null;
  const cap = batteryWh * healthPct / 100;
  if (state.chargeStage === "done" || state.chargeStage === "idle") {
    return `Pack at ${state.batteryPct.toFixed(0)}%, ${STAGE_PHRASE[state.chargeStage]}`;
  }
  return `${state.chargeW.toFixed(1)} W into a ${cap.toFixed(0)} Wh pack is ${(state.chargeW / cap).toFixed(2)} C ` +
    `at ${state.batteryPct.toFixed(0)}%: ${STAGE_PHRASE[state.chargeStage]}`;
}

export interface AdapterBar {
  /** Width of the delivered part and of the loss sliver after it. */
  out: number;
  loss: number;
  /** Where the rated output falls. */
  ratedX: number;
  /** Watts the full width stands for. */
  scaleW: number;
}

/** The adapter's wall draw as one bar: what it passes on, then what it loses. */
export function adapterBar(outW: number, lossW: number, ratedW: number, width: number): AdapterBar {
  const scaleW = Math.max(ratedW * 1.12, outW + lossW);
  const px = (w: number) => (Math.max(0, w) / scaleW) * width;
  return { out: px(outW), loss: px(lossW), ratedX: px(ratedW), scaleW };
}

export interface TempScale { x: number; steadyX: number; roomX: number; loC: number; hiC: number }

/** The surface temperature on a scale from the room to a little past the
 *  steady figure at this load (or `floorHiC`, so the scale does not jump). */
export function tempScale(
  surfaceC: number, roomC: number, steadyC: number, width: number, floorHiC = 90,
): TempScale {
  const loC = Math.min(roomC, surfaceC) - 2;
  const hiC = Math.max(floorHiC, steadyC + 5, surfaceC + 5);
  const px = (c: number) => ((Math.min(hiC, Math.max(loC, c)) - loC) / (hiC - loC)) * width;
  return { x: px(surfaceC), steadyX: px(steadyC), roomX: px(roomC), loC, hiC };
}

/** The adapter's live line. Null when the trace carries no brick. */
export function adapterLine(state: SimState | null, roomC: number): string | null {
  if (!state || state.adapterLossW == null || state.adapterSurfaceC == null) return null;
  const out = (state.adapterWallW ?? 0) - state.adapterLossW;
  const rise = state.adapterSurfaceC - roomC;
  if (out <= 0.05) {
    return `Nothing drawn: ${state.adapterLossW.toFixed(1)} W at the wall, surface ${state.adapterSurfaceC.toFixed(1)} °C`;
  }
  return `${out.toFixed(0)} W out, ${state.adapterLossW.toFixed(1)} W lost in the adapter ` +
    `(${(100 * out / (out + state.adapterLossW)).toFixed(1)}%), ${(state.adapterWallW ?? 0).toFixed(1)} W at the wall; ` +
    `surface ${state.adapterSurfaceC.toFixed(1)} °C, ${rise.toFixed(1)} K above the room`;
}

/** The supply's live line for a tower on a rated supply: DC load against the rating. */
export function supplyLine(state: SimState | null, ratingW: number): string | null {
  if (!state || !state.poweredOn) return null;
  const over = state.systemPowerW - ratingW;
  const head = `${state.systemPowerW.toFixed(0)} W of DC load on a ${ratingW.toFixed(0)} W supply`;
  return over > 0.05
    ? `${head}: ${over.toFixed(0)} W over the rating`
    : `${head}: ${(-over).toFixed(0)} W spare`;
}

/** A ledger cell in words. */
export function allowanceCell(c: { allowanceW: number; turboHeldW: number; refused: boolean }): string {
  if (c.refused) return `${c.allowanceW.toFixed(0)} W: under base power, not a build`;
  if (c.turboHeldW > 0) return `${c.allowanceW.toFixed(0)} W: ${c.turboHeldW.toFixed(0)} W of turbo held`;
  return `${c.allowanceW.toFixed(0)} W: full turbo fits`;
}
