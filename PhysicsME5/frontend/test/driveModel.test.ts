import assert from "node:assert/strict";
import { test } from "node:test";

import {
  axisTop, cellSentence, chartDescription, crossover, days, distinct,
  isDriveModelHash, readerX, series, sizeLabel,
} from "../src/driveModel.ts";
import type { ChunkCell, Streaming } from "../src/driveModel.ts";

const MIB = 1024 * 1024;
const KIB = 1024;

// Cells from GET /api/drive-model (backend/tests/test_hdd_model.py pins them).
function cell(chunk: number, strip: number, readers: number, mbs: number, touched: number, d: number): ChunkCell {
  return {
    chunkBytes: chunk, stripBytes: strip, readers, mbs, halfWidthMbs: 0.5,
    drivesTouched: touched, fullReadDays: d, slowerThanStreaming: Math.round((2066 / mbs) * 10) / 10,
    estimateMbs: mbs, estimateErrorPct: 0, limitedBy: "drives",
  };
}
const cells: ChunkCell[] = [
  cell(2 * MIB, MIB, 16, 542.2, 2.98, 4.27),
  cell(2 * MIB, 64 * KIB, 16, 235.8, 12, 9.82),
  cell(2 * MIB, 64 * KIB, 1, 121.5, 12, 19.05),
  cell(2 * MIB, MIB, 1, 106.9, 2.98, 21.65),
  cell(2 * MIB, 64 * KIB, 2, 143.3, 12, 16.15),
  cell(2 * MIB, MIB, 2, 184.4, 2.98, 12.55),
  cell(4 * MIB, MIB, 1, 198.1, 4.98, 11.69),
];
const streaming: Streaming = {
  outerMbs: 285, meanMbs: 206.6, innerMbs: 128.2, dataDrives: 10,
  setMbs: 2066, setDataTb: 200, fullReadDays: 1.12,
};

test("sizes read in binary units", () => {
  assert.equal(sizeLabel(64 * KIB), "64 KiB");
  assert.equal(sizeLabel(2 * MIB), "2 MiB");
});

test("only the exact hash opens the panel", () => {
  assert.equal(isDriveModelHash("#drive-model"), true);
  assert.equal(isDriveModelHash("#labs"), false);
  assert.equal(isDriveModelHash(""), false);
});

test("distinct values come back sorted", () => {
  assert.deepEqual(distinct(cells, "readers"), [1, 2, 16]);
  assert.deepEqual(distinct(cells, "stripBytes"), [64 * KIB, MIB]);
  assert.deepEqual(distinct(cells, "chunkBytes"), [2 * MIB, 4 * MIB]);
});

test("a series is one chunk and strip size, by readers", () => {
  const s = series(cells, 2 * MIB, 64 * KIB);
  assert.deepEqual(s.map((c) => c.readers), [1, 2, 16]);
  assert.deepEqual(s.map((c) => c.mbs), [121.5, 143.3, 235.8]);
});

test("readers sit evenly on a log axis", () => {
  assert.equal(readerX(1, 64, 10, 70), 10);
  assert.equal(readerX(64, 64, 10, 70), 70);
  assert.equal(readerX(8, 64, 10, 70), 40);
  assert.equal(readerX(1, 1, 10, 70), 10);
});

test("the axis top is a round number at or above the data", () => {
  assert.equal(axisTop(784.8), 1000);
  assert.equal(axisTop(945.9), 1000);
  assert.equal(axisTop(318.9), 500);
  assert.equal(axisTop(2066), 2500);
  assert.equal(axisTop(7200), 8000);
});

test("large strips overtake small ones at two readers", () => {
  assert.equal(crossover(series(cells, 2 * MIB, 64 * KIB), series(cells, 2 * MIB, MIB)), 2);
  assert.equal(crossover(series(cells, 2 * MIB, MIB), series(cells, 2 * MIB, 64 * KIB)), 1);
  assert.equal(crossover([], series(cells, 2 * MIB, MIB)), null);
});

test("days keep one decimal below ten", () => {
  assert.equal(days(9.82), "9.8 days");
  assert.equal(days(19.05), "19 days");
});

test("the cell sentence carries the rate, the ratio and the time", () => {
  assert.equal(
    cellSentence(cells[1], streaming),
    "2 MiB chunks on 64 KiB strips with 16 readers: 236 MB/s (±0.5), 8.8 times slower than " +
      "streaming. Each chunk touches 12 drives. Reading all 200 TB once takes 9.8 days, against 1.1 days streaming.",
  );
  assert.match(cellSentence(cells[3], streaming), /with 1 reader: 107 MB\/s/);
  assert.match(cellSentence(cells[3], streaming), /touches 3\.0 drives/);
});

test("the chart description lists every point", () => {
  const d = chartDescription(cells, 2 * MIB, streaming);
  assert.match(d, /^Chunk read rate against readers for 2 MiB chunks on 12 drives in RAID 6\./);
  assert.match(d, /64 KiB strips: 1 reader 122 MB\/s, 2 readers 143 MB\/s, 16 readers 236 MB\/s/);
  assert.match(d, /Streaming: 2066 MB\/s\.$/);
});

import { QUEUE_DEPTHS, queueDepthOption, timeCell } from "../src/driveModel.ts";

test("queue depth options name the pinned default and the model", () => {
  assert.equal(queueDepthOption(undefined), "Twin default (80 IOPS, 10 ms)");
  assert.equal(queueDepthOption(1), "1 command at a time (drive model)");
  assert.equal(queueDepthOption(32), "32 commands (drive model)");
  assert.deepEqual(QUEUE_DEPTHS, [1, 2, 4, 8, 16, 32]);
});

test("a cell past the ceiling says so", () => {
  assert.equal(timeCell(null), "past the ceiling");
  assert.equal(timeCell(88.146), "88.1 ms");
});
