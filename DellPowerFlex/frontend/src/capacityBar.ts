// TI-132: the capacity bar's segments and words. Pure, so it can be tested
// under node (test/capacityBar.test.ts). Every number is the backend's
// (backend/app/capacity.py).
import type { CapacityStep } from "./types.ts";

export type SegmentKey = "data" | "copies" | "spare" | "free" | "lost";

export interface Segment {
  key: SegmentKey;
  label: string;
  units: number; // nodes' worth of raw capacity
  percent: number; // of the whole pool's raw capacity
}

const LABELS: Record<SegmentKey, string> = {
  data: "data",
  copies: "second copies",
  spare: "spare",
  free: "free",
  lost: "lost with dead nodes",
};

export function units(n: number): string {
  return String(Number(n.toFixed(2)));
}

export function segments(row: CapacityStep, poolNodes: number): Segment[] {
  return (Object.keys(LABELS) as SegmentKey[]).map((key) => ({
    key,
    label: LABELS[key],
    units: row[key],
    percent: (100 * row[key]) / poolNodes,
  }));
}

export function missingText(row: CapacityStep): string {
  if (row.missing <= 0.0005) return "Every piece of data has its second copy.";
  return `Second copies missing: ${units(row.missing)} of a node's worth.`;
}
