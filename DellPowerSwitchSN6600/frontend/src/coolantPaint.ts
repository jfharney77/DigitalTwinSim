// DCI-381: the arithmetic behind RackView's warm side and fill front. Pure:
// numbers and strings in, numbers and strings out, so `npm test` (node --test)
// can check it against the engine's own trace without a browser.
//
// Nothing here computes a temperature. The rise is the trace's `coolantRiseC`
// (or, on the starved-branch step, its `branchRiseC`); this module only turns
// it into a colour, a tick position and a label.

// The two ends of the scale are the colours RackView already drew the cold
// and the warm side with.
export const SUPPLY_COLOUR = "#4f7cff";
export const RETURN_COLOUR = "#c97a6a";
// Pipe with no liquid in it (the factory nitrogen charge).
export const DRY_COLOUR = "#2b3950";

// The top of the rise scale, in kelvin. It is the twin's own choice, the same
// 12 K the starved-switch page uses as its first rise limit; NVIDIA states no
// rise for the SN6600-LD.
export const RISE_SCALE_K = 12;

// The share of the fill dwell spent climbing the supply manifold before the
// first branch is entered. An illustration: nobody publishes a fill sequence.
export const MANIFOLD_SHARE = 0.3;

const clamp01 = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x);

function channels(hex: string): [number, number, number] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
}

// Supply blue at 0 K, return red at the top of the scale, straight line
// between, clamped at both ends.
export function riseColour(riseC: number, scaleMax: number = RISE_SCALE_K): string {
  const t = clamp01(scaleMax > 0 ? riseC / scaleMax : 0);
  const a = channels(SUPPLY_COLOUR);
  const b = channels(RETURN_COLOUR);
  return (
    "#" +
    a
      .map((c, i) => Math.round(c + (b[i] - c) * t).toString(16).padStart(2, "0"))
      .join("")
  );
}

// How far up the supply manifold the front has climbed, 0 to 1.
export function manifoldFill(progress: number): number {
  return clamp01(clamp01(progress) / MANIFOLD_SHARE);
}

// How far along branch `order` (0 is the first to fill) the front has walked,
// 0 to 1. The branches share what is left after the manifold equally and fill
// one at a time: branch k starts only when branch k - 1 is full.
export function branchFill(order: number, progress: number, n: number): number {
  if (n <= 0) return 0;
  const p = clamp01(progress);
  if (p >= 1) return 1;
  const each = (1 - MANIFOLD_SHARE) / n;
  return clamp01((p - MANIFOLD_SHARE - order * each) / each);
}

// The spec's single entry point: -1 is the manifold, 0..n-1 the branches.
export function fillFraction(branchIndex: number, progress: number, n: number): number {
  return branchIndex < 0 ? manifoldFill(progress) : branchFill(branchIndex, progress, n);
}

// How many branches are full.
export function branchesFull(progress: number, n: number): number {
  let full = 0;
  for (let k = 0; k < n; k++) if (branchFill(k, progress, n) >= 1) full += 1;
  return full;
}

// Where the tick sits on a bar `height` tall, measured up from its foot.
export function riseTick(riseC: number, scaleMax: number, height: number): number {
  return clamp01(scaleMax > 0 ? riseC / scaleMax : 0) * height;
}

// One rise per branch: the trace's per-branch array when it carries one (the
// starved-branch step), otherwise the rack's rise for every branch.
export function branchRises(riseC: number, perBranch: number[] | undefined, n: number): number[] {
  if (perBranch && perBranch.length === n) return perBranch;
  return Array.from({ length: n }, () => riseC);
}

function watts(w: number): string {
  return w < 1000 ? `${Math.round(w)} W` : `${(w / 1000).toFixed(1)} kW`;
}

// "+8.7 K at 26.4 kW, 45.6 L/min", every figure from the trace step.
export function riseLabel(riseC: number, liquidWatts: number, flowLpm: number): string {
  return `+${riseC.toFixed(1)} K at ${watts(liquidWatts)}, ${flowLpm.toFixed(1)} L/min`;
}

// Playback lingers `total` ticks on a state and counts `remaining` down to 1
// before it moves on. Progress is 1/total on arrival and exactly 1 on the last
// tick of the dwell. A state nobody is dwelling on (stepped to by hand,
// paused) is drawn finished.
export function dwellProgress(total: number, remaining: number): number {
  if (total <= 1 || remaining <= 0) return 1;
  return clamp01((total - remaining + 1) / total);
}
