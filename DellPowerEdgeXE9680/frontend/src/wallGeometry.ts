// DCI-376: the chassis wall, as geometry. Pure: every function reads the
// anatomy the backend serves (gpu-g1..g8, nvswitch, nic-g1..g8) and the two
// counters of the power-on trace, and returns plain numbers in the anatomy's
// own units. ChassisView draws what comes back; nothing here touches the DOM.

export interface Box {
  id: string;
  label?: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

// The two rates the trace's copy quotes (backend/app/engine.py:
// NVLINK_GBPS_BIDIR and NIC_GBITS). tests/test_wall_constants.py in the
// backend reads this file and fails if either drifts from the engine.
export const NVLINK_GB_S_BIDIR = 900; // gigaBYTES per second per GPU, both directions summed (H100/H200 boards)
export const NIC_GBIT_S = 400; // gigaBITS per second per NIC, line rate, one direction
export const NVLINK_GENERATION = "H100/H200";

const BITS_PER_BYTE = 8;
// A spoke's stroke width in map units. A rail's is this over the ratio.
export const SPOKE_WIDTH = 1.2;
// A rail runs this far below its NIC's centre line, which keeps it clear of
// the labels along the top of the blocks it crosses; a spoke runs this much
// further below, so thick and thin read as a pair.
const RAIL_OFFSET = 0.6;
const SPOKE_OFFSET = 1.4;

export interface WallGauge {
  count: number;
  perGpuInsideGBs: number; // GB/s, both directions
  perGpuOutGBs: number; // GB/s, both directions, at line rate
  insideGBs: number;
  outGBs: number;
  ratio: number; // inside over out
}

/** Inside and outside the wall in one unit: gigabytes per second, both
 * directions summed. A NIC's line rate is bits one way, so it is doubled and
 * divided by eight. */
export function wallGauge(nvGBs: number, nicGbps: number, count: number): WallGauge {
  const perGpuOutGBs = (2 * nicGbps) / BITS_PER_BYTE;
  return {
    count,
    perGpuInsideGBs: nvGBs,
    perGpuOutGBs,
    insideGBs: count * nvGBs,
    outGBs: count * perGpuOutGBs,
    ratio: nvGBs / perGpuOutGBs,
  };
}

const byIndex = (boxes: readonly Box[], prefix: string): Box[] =>
  boxes
    .filter((b) => b.id.startsWith(prefix) && /^\d+$/.test(b.id.slice(prefix.length)))
    .sort((a, b) => Number(a.id.slice(prefix.length)) - Number(b.id.slice(prefix.length)));

export const gpuBoxes = (regions: readonly Box[]): Box[] => byIndex(regions, "gpu-g");
export const nicBoxes = (regions: readonly Box[]): Box[] => byIndex(regions, "nic-g");
export const switchBox = (regions: readonly Box[]): Box | null =>
  regions.find((r) => r.id === "nvswitch") ?? null;

export interface Fence {
  x: number;
  y: number;
  w: number;
  h: number;
  pips: { x: number; y: number }[]; // one per GPU, on the top edge
  label: { x: number; y: number } | null; // in the gap between the GPU rows
}

/** The NVLink domain's outline: the bounding box of the GPUs and the
 * NVSwitch, grown by `pad`, kept clear of whatever stands beside it. */
export function fence(regions: readonly Box[], pad = 0.5): Fence | null {
  const gpus = gpuBoxes(regions);
  const sw = switchBox(regions);
  if (gpus.length === 0 || !sw) return null;
  const inside = [...gpus, sw];
  const x0 = Math.min(...inside.map((b) => b.x)) - pad;
  const y0 = Math.min(...inside.map((b) => b.y)) - pad * 2;
  const x1 = Math.max(...inside.map((b) => b.x + b.w)) + pad;
  const y1 = Math.max(...inside.map((b) => b.y + b.h)) + pad * 2;
  const gx0 = Math.min(...gpus.map((b) => b.x));
  const gx1 = Math.max(...gpus.map((b) => b.x + b.w));
  const pitch = (gx1 - gx0) / gpus.length;
  const pips = gpus.map((_, i) => ({ x: gx0 + pitch * (i + 0.5), y: y0 }));
  // The label sits in the widest horizontal gap between GPU rows, if any.
  const tops = [...new Set(gpus.map((b) => b.y))].sort((a, b) => a - b);
  let label: Fence["label"] = null;
  for (let i = 1; i < tops.length; i++) {
    const above = Math.max(...gpus.filter((b) => b.y === tops[i - 1]).map((b) => b.y + b.h));
    if (tops[i] - above >= 1.5) label = { x: (gx0 + gx1) / 2, y: (above + tops[i]) / 2 };
  }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0, pips, label };
}

export function fencePath(regions: readonly Box[], r = 1.2): string {
  const f = fence(regions);
  if (!f) return "";
  const { x, y, w, h } = f;
  return (
    `M${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} ` +
    `V${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} ` +
    `H${x + r} Q${x},${y + h} ${x},${y + h - r} V${y + r} Q${x},${y} ${x + r},${y} Z`
  );
}

export interface LabelFit {
  hSize: number;
  vSize: number;
  showLabel: boolean; // horizontal label
  showVLabel: boolean; // rotated label, for tall narrow blocks
  baseline: number; // y of the horizontal label's baseline, in map units
}

/** How ChassisView fits a region's label: shrink to fit horizontally, fall
 * back to a rotated label for tall-narrow blocks, else tooltip only. The view
 * and the rails both read this, so a rail knows where a label is. */
export function labelFit(r: Box): LabelFit {
  const label = r.label ?? "";
  const len = label.length || 1;
  const hSize = Math.min(1.9, r.h * 0.45, (r.w - 1.6) / (len * 0.62));
  const vSize = Math.min(1.9, r.w * 0.42, (r.h - 1.6) / (len * 0.62));
  const showLabel = !!label && r.h > 3.4 && hSize >= 1.05;
  const showVLabel = !showLabel && !!label && r.w >= 3 && vSize >= 1.05;
  const baseline = r.y + (r.h < 6 ? r.h / 2 + hSize * 0.35 : 2.6);
  return { hSize, vSize, showLabel, showVLabel, baseline };
}

/** The box a region's horizontal label occupies, or null if it has none. */
export function labelBox(r: Box): { x0: number; x1: number; y0: number; y1: number } | null {
  const fit = labelFit(r);
  if (!fit.showLabel) return null;
  const half = ((r.label ?? "").length * 0.62 * fit.hSize) / 2 + 0.4;
  const cx = r.x + r.w / 2;
  return { x0: cx - half, x1: cx + half, y0: fit.baseline - fit.hSize, y1: fit.baseline + fit.hSize * 0.3 };
}

export interface Segment {
  index: number; // 1-based GPU number
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  width: number;
}

/** One rail per GPU, from just inside the GPU's right edge just below its own
 * NIC's centre line to just inside that NIC. Width is a spoke's over the
 * gauge ratio. */
export function rails(regions: readonly Box[], gauge: WallGauge = defaultGauge()): Segment[] {
  const gpus = gpuBoxes(regions);
  const nics = nicBoxes(regions);
  return gpus.flatMap((g, i) => {
    const n = nics[i];
    if (!n) return [];
    const y = n.y + n.h / 2 + RAIL_OFFSET;
    return [{ index: i + 1, x1: g.x + g.w, y1: y, x2: n.x + 0.5, y2: y, width: SPOKE_WIDTH / gauge.ratio }];
  });
}

/** A rail as the pieces to draw: the same straight lane, broken where it
 * would run through another region's label, so no label is struck through. */
export function railPieces(regions: readonly Box[], rail: Segment): { x1: number; x2: number }[] {
  const gaps = regions
    .map(labelBox)
    .filter((b): b is NonNullable<typeof b> => !!b && b.y0 < rail.y1 && rail.y1 < b.y1)
    .filter((b) => b.x1 > rail.x1 && b.x0 < rail.x2)
    .sort((a, b) => a.x0 - b.x0);
  const pieces: { x1: number; x2: number }[] = [];
  let x = rail.x1;
  for (const g of gaps) {
    if (g.x0 > x) pieces.push({ x1: x, x2: g.x0 });
    x = Math.max(x, g.x1);
  }
  if (x < rail.x2) pieces.push({ x1: x, x2: rail.x2 });
  return pieces;
}

/** One spoke per GPU, from its right edge into the NVSwitch, in a lane just
 * below that GPU's rail so thick and thin run side by side. */
export function spokes(regions: readonly Box[]): Segment[] {
  const gpus = gpuBoxes(regions);
  const nics = nicBoxes(regions);
  const sw = switchBox(regions);
  if (!sw) return [];
  return gpus.map((g, i) => {
    const n = nics[i];
    const lane = n ? n.y + n.h / 2 + RAIL_OFFSET + SPOKE_OFFSET : g.y + g.h / 2;
    const lo = Math.max(g.y, sw.y) + SPOKE_WIDTH / 2;
    const hi = Math.min(g.y + g.h, sw.y + sw.h) - SPOKE_WIDTH / 2;
    const y = Math.min(hi, Math.max(lo, lane));
    return { index: i + 1, x1: g.x + g.w, y1: y, x2: sw.x + sw.w / 2, y2: y, width: SPOKE_WIDTH };
  });
}

export const defaultGauge = (count = 8): WallGauge =>
  wallGauge(NVLINK_GB_S_BIDIR, NIC_GBIT_S, count);

/** What the trace's two counters light. Counts come from the state, never
 * from the step number. */
export function wallLit(
  state: { gpusInDomain: number; nicsUp: number },
  count: number,
): { pips: number; fused: boolean; rails: number; gauge: boolean } {
  const pips = Math.max(0, Math.min(count, state.gpusInDomain));
  const railsUp = Math.max(0, Math.min(count, state.nicsUp));
  return { pips, fused: count > 0 && pips === count, rails: railsUp, gauge: railsUp > 0 };
}

const tb = (gbs: number): string => {
  const v = gbs / 1000;
  return Number.isInteger(v * 10) ? v.toFixed(1) : v.toFixed(2);
};

/** The gauge's two lines of copy, built from the numbers. */
export function gaugeText(g: WallGauge): { inside: string; out: string } {
  return {
    inside: `Inside: ${g.count} × ${g.perGpuInsideGBs} GB/s = ${tb(g.insideGBs)} TB/s`,
    out: `Out: ${g.count} × ${NIC_GBIT_S} Gb/s = ${tb(g.outGBs)} TB/s both ways`,
  };
}

/** One sentence for a screen reader, for the overlay's role="img" group. */
export function wallSummary(
  state: { gpusInDomain: number; nicsUp: number },
  g: WallGauge,
): string {
  const lit = wallLit(state, g.count);
  const parts = [
    `NVLink domain fence around ${g.count} GPUs and the NVSwitch: ` +
      (lit.fused ? `closed, ${lit.pips} of ${g.count} GPUs in the domain` : `open, ${lit.pips} of ${g.count} GPUs in the domain`),
    `${lit.rails} of ${g.count} GPU-to-NIC rails up`,
  ];
  if (lit.gauge) {
    const t = gaugeText(g);
    parts.push(`${t.inside} (${NVLINK_GENERATION} boards). ${t.out}, line rate, one part in ${g.ratio} of inside`);
  }
  return parts.join(". ") + ".";
}
