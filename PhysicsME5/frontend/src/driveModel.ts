// DCI-278: the drive model's wire types (backend/app/hddmodel.py) and the
// pure helpers its panel draws with. No DOM, no fetch: unit-tested with node.

export interface DriveFigure {
  id: string;
  label: string;
  value: number;
  unit: string;
  basis: "sourced" | "estimate" | "derived";
  note: string;
}

export interface TwinConstant {
  id: string;
  label: string;
  constant: number;
  derived: number;
  unit: string;
  diffPct: number;
  note: string;
}

export interface QueuePoint { queue: number; iops: number; fitIops: number }

export interface QueueSeries {
  sizeBytes: number;
  label: string;
  points: QueuePoint[];
  exponent: number;
  fitWorstPct: number;
}

export interface DatasheetCheck {
  drive: string;
  figure: string;
  published: number;
  model: number;
  diffPct: number;
  url: string;
}

export interface Streaming {
  outerMbs: number;
  meanMbs: number;
  innerMbs: number;
  dataDrives: number;
  setMbs: number;
  setDataTb: number;
  fullReadDays: number;
}

export interface ChunkCell {
  chunkBytes: number;
  stripBytes: number;
  readers: number;
  mbs: number;
  halfWidthMbs: number;
  drivesTouched: number;
  fullReadDays: number;
  slowerThanStreaming: number;
  estimateMbs: number;
  estimateErrorPct: number;
  limitedBy: "readers" | "drives";
}

export interface DegradedCell {
  stripBytes: number;
  readers: number;
  failed: number;
  mbs: number;
  halfWidthMbs: number;
  drivesTouched: number;
}

export interface DriveModel {
  title: string;
  summary: string;
  driveName: string;
  figures: DriveFigure[];
  twinConstants: TwinConstant[];
  queue: QueueSeries[];
  datasheet: DatasheetCheck[];
  streaming: Streaming;
  setDrives: number;
  chunks: ChunkCell[];
  degraded: DegradedCell[];
  crossoverReaders: number;
  estimateWorstPct: number;
  seeds: number;
  chunksMeasured: number;
  notes: string[];
}

const KIB = 1024;
const MIB = 1024 * 1024;

export function sizeLabel(bytes: number): string {
  return bytes >= MIB ? `${bytes / MIB} MiB` : `${bytes / KIB} KiB`;
}

export function isDriveModelHash(hash: string): boolean {
  return hash === "#drive-model";
}

// The distinct values of one key, ascending.
export function distinct(cells: ChunkCell[], key: "chunkBytes" | "stripBytes" | "readers"): number[] {
  return [...new Set(cells.map((c) => c[key]))].sort((a, b) => a - b);
}

// One line of the chart: a chunk size and a strip size, by readers.
export function series(cells: ChunkCell[], chunkBytes: number, stripBytes: number): ChunkCell[] {
  return cells
    .filter((c) => c.chunkBytes === chunkBytes && c.stripBytes === stripBytes)
    .sort((a, b) => a.readers - b.readers);
}

// Readers sit on a log axis: 1, 2, 4 ... are evenly spaced.
export function readerX(readers: number, maxReaders: number, left: number, right: number): number {
  if (maxReaders <= 1) return left;
  return left + ((right - left) * Math.log2(readers)) / Math.log2(maxReaders);
}

// A round axis top at or above the largest value.
export function axisTop(max: number): number {
  const steps = [100, 200, 250, 500, 1000, 1500, 2000, 2500, 5000];
  return steps.find((s) => s >= max) ?? Math.ceil(max / 1000) * 1000;
}

export function days(d: number): string {
  return d >= 10 ? `${d.toFixed(0)} days` : `${d.toFixed(1)} days`;
}

// The smallest reader count at which the large strip reads more than the
// small one, or null if it never does. The backend states the same figure
// for 2 MiB chunks; this is for whichever chunk size is on screen.
export function crossover(small: ChunkCell[], large: ChunkCell[]): number | null {
  for (const l of large) {
    const s = small.find((c) => c.readers === l.readers);
    if (s && l.mbs > s.mbs) return l.readers;
  }
  return null;
}

// What the panel says about the chosen cell.
export function cellSentence(c: ChunkCell, s: Streaming): string {
  const drives = Number.isInteger(c.drivesTouched) ? String(c.drivesTouched) : c.drivesTouched.toFixed(1);
  return (
    `${sizeLabel(c.chunkBytes)} chunks on ${sizeLabel(c.stripBytes)} strips with ` +
    `${c.readers} ${c.readers === 1 ? "reader" : "readers"}: ${c.mbs.toFixed(0)} MB/s ` +
    `(±${c.halfWidthMbs.toFixed(1)}), ${c.slowerThanStreaming.toFixed(1)} times slower than ` +
    `streaming. Each chunk touches ${drives} drives. Reading all ${s.setDataTb.toFixed(0)} TB ` +
    `once takes ${days(c.fullReadDays)}, against ${days(s.fullReadDays)} streaming.`
  );
}

// The chart's text alternative.
export function chartDescription(cells: ChunkCell[], chunkBytes: number, s: Streaming): string {
  const parts = distinct(cells, "stripBytes").map((strip) => {
    const row = series(cells, chunkBytes, strip);
    return `${sizeLabel(strip)} strips: ` + row.map((c) => `${c.readers} ${c.readers === 1 ? "reader" : "readers"} ${c.mbs.toFixed(0)} MB/s`).join(", ");
  });
  return (
    `Chunk read rate against readers for ${sizeLabel(chunkBytes)} chunks on ${s.dataDrives + 2} drives in RAID 6. ` +
    parts.join(". ") + `. Streaming: ${s.setMbs.toFixed(0)} MB/s.`
  );
}

// Queue depth on a 7.2k drive (DCI-278): GET /api/queue-depth.
export interface QueueDepthRow { queueDepth: number; ceilingIops: number; unloadedMs: number; timeAtDriveMs: (number | null)[] }
export interface QueueDepthTable {
  note: string;
  pinnedIops: number;
  pinnedLatencyMs: number;
  loadIops: number[];
  rows: QueueDepthRow[];
  basis: string;
}

export const QUEUE_DEPTHS = [1, 2, 4, 8, 16, 32];

// The build panel's option for a depth; "" is the pinned default.
export function queueDepthOption(q: number | undefined, pinnedIops = 80, pinnedMs = 10): string {
  if (q === undefined) return `Twin default (${pinnedIops} IOPS, ${pinnedMs} ms)`;
  return q === 1 ? "1 command at a time (drive model)" : `${q} commands (drive model)`;
}

// A table cell: a time, or the reason there is none.
export function timeCell(v: number | null): string {
  return v === null ? "past the ceiling" : `${v.toFixed(1)} ms`;
}
