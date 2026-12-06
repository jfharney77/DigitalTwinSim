// The two busbars' copper, drawn to scale (DCI-041). Pure: no React, no DOM.
//
// Every number here is a field of the trace step or of the response's
// `crossSection` block, or is computed from them below. Nothing is typed in:
// the side of a square is the square root of the step's own conductor
// cross-section, and the glow is the busbar's own loss at this step over
// the 54 V busbar's loss at the rated megawatt.

export interface CrossSectionBlock {
  volts: number;
  cfVolts: number;
  lossWatts: number[];
  cfLossWatts: number[];
  referenceLossWatts: number;
  currentRatio: number;
  currentDensityAPerMm2: number;
  busbarLengthM: number;
  caption: string;
}

// The trace fields the drawing reads. A PowerPathState has all of them.
export interface CrossSectionState {
  busbarAmps: number;
  conductorMm2: number;
  busbarCopperKg: number;
  cfBusbarAmps: number;
  cfConductorMm2: number;
  cfBusbarCopperKg: number;
}

export interface Bar {
  volts: number;
  // Side of a square conductor of this cross-section, millimetres.
  sideMm: number;
  // The same side in drawing units, on the scale both squares share.
  side: number;
  amps: number;
  mm2: number;
  copperKg: number;
  lossWatts: number;
  // Loss over the glow's full scale, before the clamp.
  intensity: number;
  // What is drawn: the intensity held inside [GLOW_FLOOR, 1].
  glow: number;
}

export interface CrossSections {
  bar: Bar;
  cf: Bar;
  // Side of the 54 V square over the side of the other: sqrt of the areas.
  sideRatio: number;
  // Drawing units per millimetre, and the scale bar's length in both.
  unitsPerMm: number;
  scaleBarMm: number;
  scaleBar: number;
}

// The faintest a glow is drawn, so a cold bar still reads as a bar.
export const GLOW_FLOOR = 0.08;
// The scale bar's length. A drawing choice, printed beside the bar.
export const SCALE_BAR_MM = 10;

export function clampGlow(intensity: number): number {
  if (!Number.isFinite(intensity)) return GLOW_FLOOR;
  return Math.min(1, Math.max(GLOW_FLOOR, intensity));
}

// `bigSide` is how many drawing units the larger square's side gets.
export function crossSections(
  state: CrossSectionState,
  block: CrossSectionBlock,
  step: number,
  bigSide: number,
): CrossSections {
  const sideMm = Math.sqrt(state.conductorMm2);
  const cfSideMm = Math.sqrt(state.cfConductorMm2);
  const largest = Math.max(sideMm, cfSideMm);
  const unitsPerMm = largest > 0 ? bigSide / largest : 0;
  const ref = block.referenceLossWatts;
  const make = (
    volts: number,
    side: number,
    amps: number,
    mm2: number,
    copperKg: number,
    loss: number,
  ): Bar => {
    const intensity = ref > 0 ? loss / ref : 0;
    return {
      volts,
      sideMm: side,
      side: side * unitsPerMm,
      amps,
      mm2,
      copperKg,
      lossWatts: loss,
      intensity,
      glow: clampGlow(intensity),
    };
  };
  return {
    bar: make(
      block.volts,
      sideMm,
      state.busbarAmps,
      state.conductorMm2,
      state.busbarCopperKg,
      block.lossWatts[step] ?? 0,
    ),
    cf: make(
      block.cfVolts,
      cfSideMm,
      state.cfBusbarAmps,
      state.cfConductorMm2,
      state.cfBusbarCopperKg,
      block.cfLossWatts[step] ?? 0,
    ),
    sideRatio: sideMm > 0 ? cfSideMm / sideMm : 0,
    unitsPerMm,
    scaleBarMm: SCALE_BAR_MM,
    scaleBar: SCALE_BAR_MM * unitsPerMm,
  };
}

const nf = new Intl.NumberFormat("en-US");

export function fmtAmps(a: number): string {
  return `${nf.format(Math.round(a))} A`;
}
export function fmtMm2(a: number): string {
  return `${nf.format(Math.round(a))} mm²`;
}
export function fmtKg(k: number): string {
  return `${nf.format(Math.round(k))} kg`;
}
export function fmtLoss(w: number): string {
  return `${nf.format(Math.round(w))} W`;
}
export function fmtSide(mm: number): string {
  return `${mm.toFixed(1)} mm`;
}

// The drawing's accessible name: both bars' four numbers, in words.
export function describeCrossSections(x: CrossSections): string {
  const one = (b: Bar) =>
    `${b.volts} V busbar: ${fmtSide(b.sideMm)} a side, ${fmtMm2(b.mm2)}, ` +
    `${fmtAmps(b.amps)} at this step, ${fmtKg(b.copperKg)} of copper, ` +
    `${fmtLoss(b.lossWatts)} lost as heat at this step`;
  return `Busbar cross-sections to scale. ${one(x.bar)}. ${one(x.cf)}.`;
}
