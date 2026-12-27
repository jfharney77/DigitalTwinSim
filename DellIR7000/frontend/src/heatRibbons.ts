// DCI-246: the heat ledger's geometry. Pure: a trace step and the anatomy in,
// widths and positions (anatomy units) out, so `npm test` can check that the
// two ribbons close the bar without drawing anything.

export interface LedgerStep {
  itLoadWatts: number;
  liquidWatts: number;
  airWatts: number;
  flowLpm: number;
  riseK: number;
}

interface Box {
  id: string;
  kind: string;
  x: number;
  w: number;
}

export interface Ribbon {
  /** Left edge where the heat leaves its source. */
  fromX: number;
  /** Left edge where it lands on the bar. */
  toX: number;
  width: number;
}

export interface HeatRibbons {
  bar: { x: number; width: number };
  liquid: Ribbon;
  air: Ribbon;
  /** liquid / IT load, 0 to 1. */
  share: number;
  /** Where the 85% line falls on the bar. */
  floorX: number;
}

/** One scale for both ribbons and the bar, so their widths can be added. */
export const FULL_WATTS = 264_000;
export const FULL_WIDTH = 66;
/** The share the liquid must carry (backend/tests/test_engine.py). */
export const LIQUID_FLOOR = 0.85;

export function wattsToWidth(watts: number): number {
  return (watts / FULL_WATTS) * FULL_WIDTH;
}

/** Null when there is no heat: no ribbon is drawn, whatever the flow. */
export function heatRibbons(step: LedgerStep, regions: readonly Box[]): HeatRibbons | null {
  if (step.itLoadWatts <= 0) return null;
  const plates = regions.filter((r) => r.kind === "coldplate");
  const door = regions.find((r) => r.kind === "airdoor");
  const ret = regions.find((r) => r.id === "manifold-return");
  if (plates.length === 0 || !door || !ret) return null;

  const liquidW = wattsToWidth(step.liquidWatts);
  const airW = wattsToWidth(step.airWatts);
  const barW = wattsToWidth(step.itLoadWatts);
  // The bar ends under the return manifold, where both streams meet.
  const barX = ret.x + ret.w / 2 - barW;
  const platesRight = Math.max(...plates.map((r) => r.x + r.w));
  return {
    bar: { x: barX, width: barW },
    liquid: { fromX: platesRight - liquidW, toX: barX, width: liquidW },
    air: { fromX: door.x, toX: barX + liquidW, width: airW },
    share: step.liquidWatts / step.itLoadWatts,
    floorX: barX + LIQUID_FLOOR * barW,
  };
}

/** A ribbon of constant horizontal width between two heights. */
export function ribbonPath(r: Ribbon, y0: number, y1: number, dx = 0): string {
  const a = r.fromX + dx;
  const b = r.toX + dx;
  const m = (y0 + y1) / 2;
  return (
    `M${a} ${y0}C${a} ${m} ${b} ${m} ${b} ${y1}` +
    `H${b + r.width}C${b + r.width} ${m} ${a + r.width} ${m} ${a + r.width} ${y0}Z`
  );
}

/** The gauge's scale, K. Its fill is the rise over this. */
export const GAUGE_MAX_K = 15;

export function gaugeFill(riseK: number): number {
  return Math.max(0, Math.min(1, riseK / GAUGE_MAX_K));
}

export function kilowatts(watts: number): string {
  return `${Math.round(watts / 100) / 10} kW`;
}

export function idleText(step: LedgerStep): string {
  return step.flowLpm > 0
    ? `No heat yet. Coolant is moving at ${step.flowLpm} L/min.`
    : "No heat yet, and the coolant is not moving.";
}
