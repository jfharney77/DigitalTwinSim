// DCI-336: where the byte ticks and digest cells go. Pure layout and wording;
// every count shown comes from the backend (GET /api/evidence).

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface BlockChange {
  name: string;
  size: number;
  changed: number[];
}

export interface Tick extends Rect {
  offset: number;
  changed: boolean;
}

export interface BlockStrip {
  name: string;
  size: number;
  changedCount: number;
  // Baseline of the block's name, and its size in map units.
  labelX: number;
  labelY: number;
  labelSize: number;
  ticks: Tick[];
}

/** Bytes drawn on one row of a block's strip. */
export const BYTES_PER_ROW = 128;
// Heights in map units before fitting: a name line, a row of ticks, the gap
// between rows of one block, and the gap between blocks.
const LABEL_H = 1.3;
const ROW_H = 0.85;
const ROW_GAP = 0.15;
const BLOCK_GAP = 0.45;

export function rowsFor(size: number): number {
  return Math.max(1, Math.ceil(size / BYTES_PER_ROW));
}

/** One strip per block, stacked in `rect`: each byte a tick, 128 to a row,
 * so a strip's length is the block's size. Shrinks to fit the height. */
export function blockStrips(blocks: BlockChange[], rect: Rect): BlockStrip[] {
  if (blocks.length === 0) return [];
  const natural =
    blocks.reduce(
      (sum, b) => sum + LABEL_H + rowsFor(b.size) * ROW_H + (rowsFor(b.size) - 1) * ROW_GAP,
      0,
    ) +
    (blocks.length - 1) * BLOCK_GAP;
  const k = Math.min(1, rect.h / natural);
  const tickW = rect.w / BYTES_PER_ROW;
  let y = rect.y;
  return blocks.map((b) => {
    const changed = new Set(b.changed);
    const labelY = y + LABEL_H * k * 0.8;
    y += LABEL_H * k;
    const top = y;
    const ticks: Tick[] = [];
    for (let i = 0; i < b.size; i++) {
      const row = Math.floor(i / BYTES_PER_ROW);
      ticks.push({
        offset: i,
        changed: changed.has(i),
        x: rect.x + (i % BYTES_PER_ROW) * tickW,
        y: top + row * (ROW_H + ROW_GAP) * k,
        w: tickW,
        h: ROW_H * k,
      });
    }
    const rows = rowsFor(b.size);
    y += (rows * ROW_H + (rows - 1) * ROW_GAP + BLOCK_GAP) * k;
    return {
      name: b.name,
      size: b.size,
      changedCount: changed.size,
      labelX: rect.x,
      labelY,
      labelSize: LABEL_H * k * 0.85,
      ticks,
    };
  });
}

export interface DigestCell extends Rect {
  index: number;
  // The hex character's value, 0 to 15.
  value: number;
}

export const DIGEST_COLUMNS = 16;

/** A hex digest as a grid of square cells, 16 to a row (8 rows for
 * SHA-512), fitted to `rect` from its top-left corner. */
export function digestCells(full: string, rect: Rect): DigestCell[] {
  if (full.length === 0) return [];
  const rows = Math.ceil(full.length / DIGEST_COLUMNS);
  const size = Math.min(rect.w / DIGEST_COLUMNS, rect.h / rows);
  return Array.from(full, (ch, index) => ({
    index,
    value: parseInt(ch, 16),
    x: rect.x + (index % DIGEST_COLUMNS) * size,
    y: rect.y + Math.floor(index / DIGEST_COLUMNS) * size,
    w: size,
    h: size,
  }));
}

/** The box a digest grid really fills inside `rect`. */
export function digestBox(length: number, rect: Rect): Rect {
  const rows = Math.ceil(length / DIGEST_COLUMNS);
  const size = Math.min(rect.w / DIGEST_COLUMNS, rect.h / Math.max(rows, 1));
  return { x: rect.x, y: rect.y, w: size * DIGEST_COLUMNS, h: size * rows };
}

/** Sixteen steps of one colour: the opacity for a hex value. */
export function nibbleOpacity(value: number): number {
  return 0.1 + (0.9 * value) / 15;
}

/** Indices at which two digests differ. Either empty: nothing to compare. */
export function diffMask(a: string, b: string): number[] {
  if (a.length === 0 || b.length === 0) return [];
  const out: number[] = [];
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    if (a[i] !== b[i]) out.push(i);
  }
  return out;
}

function pct(part: number, whole: number): string {
  return `${((100 * part) / whole).toFixed(1)}%`;
}

export interface EvidenceCounts {
  imageBytes: number;
  bytesChanged: number;
  measuredDigestFull: string;
  digestCells: number;
  digestBits: number;
  digestCellsDiffering: number;
  digestBitsDiffering: number;
}

/** The line under the map. Counts are the backend's; only the wording and
 * the percentages are made here. */
export function caption(e: EvidenceCounts): string {
  const bytes =
    e.bytesChanged === 0
      ? `0 of ${e.imageBytes} bytes changed`
      : `${e.bytesChanged} of ${e.imageBytes} bytes changed (${pct(e.bytesChanged, e.imageBytes)})`;
  if (e.measuredDigestFull === "") return `${bytes} · nothing measured yet`;
  if (e.digestBitsDiffering === 0) {
    return e.bytesChanged === 0
      ? `${bytes} · all ${e.digestCells} digest characters match`
      : `${bytes} · the last measurement was taken before the change, so its digest still matches`;
  }
  return (
    `${bytes} · ${e.digestBitsDiffering} of ${e.digestBits} digest bits differ ` +
    `(${pct(e.digestBitsDiffering, e.digestBits)}), ` +
    `${e.digestCellsDiffering} of ${e.digestCells} characters`
  );
}

/** One sentence for a screen reader, for the marks the caption does not name. */
export function describe(e: EvidenceCounts & { blockChanges: BlockChange[] }): string {
  const blocks = e.blockChanges
    .map((b) => `${b.name} ${b.size} bytes, ${b.changed.length} changed`)
    .join("; ");
  return `Image blocks: ${blocks}. ${caption(e)}.`;
}
