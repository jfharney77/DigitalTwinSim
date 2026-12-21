// DCI-366: the twelve memory channels as lanes, and the sweep time.
//
// A lane is one channel's share of the bandwidth ceiling: the bus speed in
// MT/s x 8 bytes, in GB/s, and nothing when the channel holds no DIMM. All
// twelve run at one bus speed, so one channel with two DIMMs narrows every
// lane. The sweep is capacity over the ceiling: the seconds one pass over
// all installed memory would take at that ceiling. Both are ceilings from
// arithmetic, not measurements.
//
// Everything is computed from what the backend serves (the anatomy's channel
// map and each step's channelDimms, busMts, capacityGb, bandwidthGbps). The
// backend's tests keep test/fixtures/lanes.json equal to the engine, and
// test/channelLanes.test.ts checks this file against it.
//
// Pure: no React, no DOM.

export interface Box {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface ChannelSlots {
  channel: string;
  slotIds: string[];
}

export interface LaneStep {
  channelDimms: number[];
  busMts: number;
  capacityGb: number;
  bandwidthGbps: number;
}

export interface Lane {
  channel: string;
  slotIds: string[];
  dimms: number;
  // This channel's ceiling, GB/s; 0 when empty.
  gbps: number;
  // Share of the widest lane in the trace, 0 to 1.
  share: number;
  empty: boolean;
  // Two DIMMs on this channel: a cause of the slower bus.
  doubled: boolean;
  // Populated, and running below the fastest speed in the trace.
  slowed: boolean;
  // From the processor's edge to the midpoint of the slot pair, in the
  // anatomy's own units.
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

const BYTES_PER_TRANSFER = 8;

/** One channel's ceiling in GB/s at a bus speed in MT/s. */
export const laneGbps = (dimms: number, busMts: number): number =>
  dimms > 0 ? (busMts * BYTES_PER_TRANSFER) / 1000 : 0;

/** The fastest bus speed any step of the trace reaches, MT/s. */
export const fastestMts = (trace: LaneStep[]): number =>
  trace.reduce((m, s) => Math.max(m, s.busMts), 0);

// Lanes leave the processor above and below its middle, where the slot
// labels are, three each way on each side.
const OFFSETS = [-3, 3, -5.5, 5.5, -8, 8];

export function channelLanes(
  channels: ChannelSlots[],
  regions: Box[],
  processorId: string,
  step: LaneStep,
  referenceMts: number,
): Lane[] {
  const byId = new Map(regions.map((r) => [r.id, r]));
  const cpu = byId.get(processorId);
  if (!cpu) return [];
  const cpuMid = cpu.x + cpu.w / 2;
  const cy = cpu.y + cpu.h / 2;
  const ref = laneGbps(1, referenceMts);
  const placed = channels.flatMap((c, i) => {
    const boxes = c.slotIds.flatMap((id) => byId.get(id) ?? []);
    if (boxes.length === 0) return [];
    const mid = boxes.reduce((a, b) => a + b.x + b.w / 2, 0) / boxes.length;
    return [{ c, i, mid, left: mid < cpuMid }];
  });
  const lanes: Lane[] = [];
  for (const left of [true, false]) {
    // Nearest pair first, so the inner lanes are the short ones.
    const side = placed
      .filter((p) => p.left === left)
      .sort((a, b) => Math.abs(a.mid - cpuMid) - Math.abs(b.mid - cpuMid));
    side.forEach((p, rank) => {
      const dimms = step.channelDimms[p.i] ?? 0;
      const gbps = laneGbps(dimms, step.busMts);
      const y = cy + OFFSETS[rank % OFFSETS.length];
      lanes.push({
        channel: p.c.channel,
        slotIds: p.c.slotIds,
        dimms,
        gbps,
        share: ref > 0 ? gbps / ref : 0,
        empty: dimms === 0,
        doubled: dimms >= 2,
        slowed: dimms > 0 && step.busMts < referenceMts,
        x1: left ? cpu.x : cpu.x + cpu.w,
        y1: y,
        x2: p.mid,
        y2: y,
      });
    });
  }
  return lanes.sort((a, b) => a.channel.localeCompare(b.channel));
}

/** Seconds to read every installed byte once at the ceiling; null when empty. */
export function sweepSeconds(step: LaneStep): number | null {
  if (!step.capacityGb || !step.bandwidthGbps) return null;
  return step.capacityGb / step.bandwidthGbps;
}

export const SWEEP_AXIS_SECONDS = 5;

export interface Sweep {
  seconds: number | null;
  // Share of the fixed axis, 0 to 1.
  share: number;
  // The first build with one DIMM on every channel, for the reference tick.
  referenceSeconds: number | null;
  referenceShare: number;
}

export function sweep(step: LaneStep, trace: LaneStep[]): Sweep {
  const seconds = sweepSeconds(step);
  const full = trace.find((s) => s.channelDimms.length > 0 && s.channelDimms.every((n) => n === 1));
  const referenceSeconds = full ? sweepSeconds(full) : null;
  const share = (s: number | null) =>
    s === null ? 0 : Math.min(1, Math.max(0, s / SWEEP_AXIS_SECONDS));
  return { seconds, share: share(seconds), referenceSeconds, referenceShare: share(referenceSeconds) };
}

const n = (x: number) => x.toLocaleString("en-US");
const f1 = (x: number) => x.toFixed(1);
export const seconds2 = (x: number) => x.toFixed(2);

/** What the lanes show, in sentences, for the caption and a screen reader. */
export function laneSummary(lanes: Lane[], step: LaneStep): string[] {
  const live = lanes.filter((l) => !l.empty);
  const empty = lanes.length - live.length;
  if (live.length === 0) {
    return [`No memory installed: ${lanes.length} empty channels, and nothing to carry.`];
  }
  const out = [
    live.length === 1
      ? `1 lane at ${f1(live[0].gbps)} GB/s, on a bus running at ${n(step.busMts)} MT/s.`
      : `${live.length} lanes at ${f1(live[0].gbps)} GB/s each, ` +
        `${f1(step.bandwidthGbps)} GB/s in all, on a bus running at ${n(step.busMts)} MT/s.`,
  ];
  if (empty > 0) {
    out.push(`${empty} ${empty === 1 ? "channel is" : "channels are"} empty and ${empty === 1 ? "carries" : "carry"} nothing.`);
  }
  const doubled = live.filter((l) => l.doubled).map((l) => l.channel);
  if (doubled.length === 1) {
    out.push(
      live.length > 1
        ? `Channel ${doubled[0]} holds two DIMMs, and that one channel sets the speed of all ${live.length}.`
        : `Channel ${doubled[0]} holds two DIMMs, which sets the bus speed.`,
    );
  } else if (doubled.length > 1) {
    out.push(
      doubled.length === live.length
        ? `Every populated channel holds two DIMMs; one would be enough to set this speed.`
        : `Channels ${doubled.join(", ")} hold two DIMMs; one would be enough to set this speed.`,
    );
  } else {
    out.push("No channel holds two DIMMs.");
  }
  return out;
}

export function sweepText(s: Sweep): string {
  if (s.seconds === null) return "No memory installed, so there is nothing to read.";
  return `${seconds2(s.seconds)} s to read all memory once at the ceiling.`;
}
