// Layout of the executions strip (DCI-281). Pure: no React, no constants
// from any one run, so the overflow scenario and lab runs draw the same way.

export interface ExecutionRecord {
  id: number;
  dispatchUs: number;
  size: number;
  execUs: number;
  oldestWaitUs: number;
  reason: string;
}

export type Lane = "dynamic" | "single";

export interface ExecutionBlock {
  lane: Lane;
  id: number;
  x: number;
  w: number;
  // Height of the block, and how far the wait line sits above its top.
  h: number;
  tailX: number;
  tailRise: number;
  reason: string;
  record: ExecutionRecord;
}

export interface StripLayout {
  endUs: number;
  blocks: ExecutionBlock[];
  cursorX: (elapsedUs: number) => number;
}

// A block never gets narrower than this, so a short run still shows.
export const MIN_BLOCK_W = 0.4;

export function layoutStrip(
  batches: ExecutionRecord[],
  singleBatches: ExecutionRecord[],
  width: number,
  laneHeight: number,
  headroom: number,
  maxBatchSize: number,
): StripLayout {
  const all = [...batches, ...singleBatches];
  const endUs = Math.max(1, ...all.map((b) => b.dispatchUs + b.execUs));
  const maxWait = Math.max(1, ...all.map((b) => b.oldestWaitUs));
  const tallest = Math.max(1, maxBatchSize, ...all.map((b) => b.size));
  const at = (us: number) => (us / endUs) * width;
  const place = (lane: Lane) => (b: ExecutionRecord): ExecutionBlock => {
    const h = (b.size / tallest) * laneHeight;
    return {
      lane,
      id: b.id,
      x: at(b.dispatchUs),
      w: Math.max(MIN_BLOCK_W, at(b.execUs)),
      h,
      tailX: at(b.dispatchUs - b.oldestWaitUs),
      // Longer waits sit higher, so a growing queue reads as a rising fan
      // and the lines do not cover each other.
      tailRise: 0.4 + (b.oldestWaitUs / maxWait) * (headroom + laneHeight - h - 0.6),
      reason: b.reason,
      record: b,
    };
  };
  return {
    endUs,
    blocks: [...batches.map(place("dynamic")), ...singleBatches.map(place("single"))],
    cursorX: (elapsedUs) => Math.min(width, Math.max(0, at(elapsedUs))),
  };
}

const ms = (us: number) => `${(us / 1000).toFixed(1)} ms`;

const WHY: Record<string, string> = {
  delay: "left when the delay ran out",
  full: "left because the batch was full",
  "instance-free": "left when the instance came free",
  shape: "left because the next request had another shape",
};

export function executionTitle(lane: Lane, b: ExecutionRecord): string {
  const why = lane === "single" ? "batching is off" : (WHY[b.reason] ?? b.reason);
  return (
    `Execution ${b.id}: ${b.size} ${b.size === 1 ? "request" : "requests"}, ` +
    `dispatched at ${ms(b.dispatchUs)}, ran ${ms(b.execUs)}, ` +
    `oldest waited ${ms(b.oldestWaitUs)}, ${why}.`
  );
}

export function laneSummary(batches: ExecutionRecord[]): string {
  const busy = batches.reduce((t, b) => t + b.execUs, 0);
  return `${batches.length} executions, ${ms(busy)} of GPU time`;
}
