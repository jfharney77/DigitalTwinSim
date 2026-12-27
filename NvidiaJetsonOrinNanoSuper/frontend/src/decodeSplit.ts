// DCI-343: the arithmetic behind DecodeSplit's bars. The backend fits the
// model (backend/app/decode.py) and serves its inputs; this file reads one
// token's time off them for any context length, so the slider needs no
// request. test/decodeSplit.test.ts checks it against the backend's table.

export interface DecodeRowInput {
  modeId: string;
  memoryMaxMhz: number;
  gpuMaxMhz: number;
  cpuMaxMhz: number;
}

export interface DecodeInputs {
  weightGb: number;
  bytesScale: number;
  gSMhz: number;
  hSMhz: number;
  kvBytesPerCtxToken: number;
}

export interface TokenSplit {
  modeId: string;
  bytesGb: number;
  memoryMs: number;
  gpuMs: number;
  cpuMs: number;
  totalMs: number;
  rate: number;
}

// The module's 128-bit LPDDR5 moves 16 bytes twice per memory clock:
// 2,133 MHz is 68.3 GB/s and 3,199 MHz is 102.4 GB/s.
const BUS_BYTES = 16;

export function bandwidthGbS(memoryMaxMhz: number): number {
  return (memoryMaxMhz * 2 * BUS_BYTES) / 1000;
}

export function bytesPerTokenGb(inputs: DecodeInputs, context: number): number {
  return inputs.weightGb * inputs.bytesScale + (context * inputs.kvBytesPerCtxToken) / 1e9;
}

export function tokenSplit(row: DecodeRowInput, inputs: DecodeInputs, context = 0): TokenSplit {
  if (!(context >= 0)) throw new Error(`context must be zero or more, got ${context}`);
  const bytesGb = bytesPerTokenGb(inputs, context);
  const memoryMs = (bytesGb / bandwidthGbS(row.memoryMaxMhz)) * 1000;
  const gpuMs = (inputs.gSMhz / row.gpuMaxMhz) * 1000;
  const cpuMs = (inputs.hSMhz / row.cpuMaxMhz) * 1000;
  const totalMs = memoryMs + gpuMs + cpuMs;
  return { modeId: row.modeId, bytesGb, memoryMs, gpuMs, cpuMs, totalMs, rate: 1000 / totalMs };
}

export interface BarSegment {
  part: "memory" | "gpu" | "cpu";
  x: number;
  width: number;
  ms: number;
}

// Segments of one bar, laid end to end from `left`, at `pxPerMs`. A part
// with no time gets no segment.
export function barSegments(split: TokenSplit, left: number, pxPerMs: number): BarSegment[] {
  const parts: [BarSegment["part"], number][] = [
    ["memory", split.memoryMs],
    ["gpu", split.gpuMs],
    ["cpu", split.cpuMs],
  ];
  const out: BarSegment[] = [];
  let x = left;
  for (const [part, ms] of parts) {
    if (ms <= 0) continue;
    out.push({ part, x, width: ms * pxPerMs, ms });
    x += ms * pxPerMs;
  }
  return out;
}

// One scale for every row and every slider position: the slowest row at
// the longest context fills the track.
export function pxPerMs(
  rows: DecodeRowInput[],
  inputs: DecodeInputs,
  maxContext: number,
  track: number,
): number {
  const slowest = Math.max(...rows.map((r) => tokenSplit(r, inputs, maxContext).totalMs));
  return track / slowest;
}

export function percent(share: number): string {
  return `${Math.round(share * 100)}%`;
}
