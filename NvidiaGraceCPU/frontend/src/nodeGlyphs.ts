// DCI-316: the watts drawn on the node map. Every figure here is read from
// one trace step (backend/app/engine.py); this file only splits and scales
// them, so NodeView stays a renderer and the split is tested
// (test/nodeGlyphs.test.ts). Nothing here imports React or the DOM.
//
// The DIMM figures (cfMemoryWatts, cfNodeWatts, cfNodesWithinBudget) are the
// twin's yardstick node: the same node with its memory in DIMM slots, costed
// from NVIDIA's "approximately one fifth the power of conventional DDR5
// memory". They are not a product's measured figures.

export interface GlyphStep {
  coresWatts: number;
  memoryWatts: number;
  restWatts: number;
  nodeWatts: number;
  memoryBandwidthGbps: number;
  nodesWithinBudget: number;
  coresWithinBudget: number;
  cfMemoryWatts: number;
  cfNodeWatts: number;
  cfNodesWithinBudget: number;
  cfCoresWithinBudget: number;
}

// The wording the compare view uses for the same caveat.
export const YARDSTICK_NOTE =
  "With DIMMs is a yardstick computed by this twin from NVIDIA's one-fifth power claim, not a product.";

// A bank at its full share of one processor's 500 GB/s is half this.
export const BAND_FULL_GBPS = 500;
// Mounting positions in the rack strip (a 42-unit rack of 1U nodes).
export const RACK_POSITIONS = 42;

export interface BankTag {
  id: string;
  watts: number;
  dimmWatts: number;
  gbps: number;
  // 0..1: the solid bar's length when the dashed DIMM bar is the full width.
  barFraction: number;
  // 0..1 of the bank's own height: how tall its connection band is.
  bandFraction: number;
}

export function bankTags(step: GlyphStep, bankIds: readonly string[]): BankTag[] {
  const n = bankIds.length;
  if (n === 0) return [];
  return bankIds.map((id) => {
    const watts = step.memoryWatts / n;
    const dimmWatts = step.cfMemoryWatts / n;
    const gbps = step.memoryBandwidthGbps / n;
    return {
      id,
      watts,
      dimmWatts,
      gbps,
      barFraction: dimmWatts > 0 ? Math.min(watts / dimmWatts, 1) : 0,
      bandFraction: Math.min(gbps / BAND_FULL_GBPS, 1),
    };
  });
}

export type LedgerPart = "cores" | "memory" | "rest";

export interface LedgerSegment {
  part: LedgerPart;
  watts: number;
  // Fractions of nodeWatts, running left to right from 0 to 1.
  from: number;
  to: number;
}

export interface LedgerStrip {
  segments: LedgerSegment[];
  // (cfMemoryWatts - memoryWatts) / nodeWatts: how far past the end of the
  // strip the same node's memory would reach in DIMM slots.
  dimmOverrun: number;
  dimmOverrunWatts: number;
  nodeWatts: number;
}

export function ledgerStrip(step: GlyphStep): LedgerStrip {
  const total = step.nodeWatts;
  // Standby draws 10 W with no memory figure on either design: nothing to
  // compare, so nothing is drawn.
  if (total <= 0 || step.memoryWatts <= 0) {
    return { segments: [], dimmOverrun: 0, dimmOverrunWatts: 0, nodeWatts: 0 };
  }
  const parts: [LedgerPart, number][] = [
    ["cores", step.coresWatts],
    ["memory", step.memoryWatts],
    ["rest", step.restWatts],
  ];
  let at = 0;
  const segments = parts.map(([part, watts]) => {
    const from = at / total;
    at += watts;
    return { part, watts, from, to: at / total };
  });
  const extra = Math.max(step.cfMemoryWatts - step.memoryWatts, 0);
  return { segments, dimmOverrun: extra / total, dimmOverrunWatts: extra, nodeWatts: total };
}

export interface RackMarks {
  fits: number;
  withDimms: number;
  gapNodes: number;
  gapCores: number;
}

export function rackMarks(step: GlyphStep): RackMarks {
  const fits = step.nodesWithinBudget;
  const withDimms = step.cfNodesWithinBudget;
  if (fits <= 0 || withDimms <= 0) {
    return { fits: 0, withDimms: 0, gapNodes: 0, gapCores: 0 };
  }
  return {
    fits,
    withDimms,
    gapNodes: Math.max(fits - withDimms, 0),
    // The engine's own core counts, not a cores-per-node constant typed here.
    gapCores: Math.max(step.coresWithinBudget - step.cfCoresWithinBudget, 0),
  };
}

// Where a mark "after position n" sits, as a fraction of the strip's tick
// run: the boundary between tick n and tick n + 1 (1-based).
export function markFraction(n: number, positions: number = RACK_POSITIONS): number {
  return Math.min(Math.max(n, 0), positions) / positions;
}

export const fmt = (w: number) => (Number.isInteger(w) ? String(w) : w.toFixed(1));

// What a screen reader hears after a bank's name.
export function bankReadout(tag: BankTag): string {
  if (tag.watts <= 0) return "0 W on this step";
  return `${fmt(tag.watts)} W here, ${fmt(tag.dimmWatts)} W as DIMMs by the twin's yardstick, ${fmt(tag.gbps)} GB/s`;
}

export function ledgerCaption(strip: LedgerStrip): string {
  if (strip.segments.length === 0) return "";
  const [c, m, r] = strip.segments;
  return `cores ${fmt(c.watts)} W · memory ${fmt(m.watts)} W · rest ${fmt(r.watts)} W · as DIMMs +${fmt(strip.dimmOverrunWatts)} W`;
}

export function gapCaption(marks: RackMarks): string {
  if (marks.gapNodes <= 0) return "";
  return `${marks.gapNodes} nodes, ${marks.gapCores.toLocaleString("en-US")} cores the slots would cost`;
}
