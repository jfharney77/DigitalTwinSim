import type { ModuleRequest, ModuleVerdict } from "./types";

// #stream=<mts>/<lines>/<shareOnA> loads that request stream into the panel.
// The backend checks the values: one it does not offer is a 404 the page shows.
export function streamHash(r: ModuleRequest): string {
  return `stream=${r.mts}/${r.lines}/${r.shareOnA}`;
}

export function streamFromHash(hash: string): ModuleRequest | null {
  const m = hash.match(/^#stream=(\d+)\/(\d+)\/(\d+)$/);
  return m ? { mts: Number(m[1]), lines: Number(m[2]), shareOnA: Number(m[3]) } : null;
}

export interface Lane {
  id: "a" | "b";
  label: string;
  // Share of the stream's finish time this subchannel spends busy, 0 to 1.
  busy: number;
  text: string;
}

// One bar per subchannel, as long as the time it is busy. The stream ends
// with the longer bar, so at least one bar always reaches the end.
export function lanes(v: ModuleVerdict): Lane[] {
  return v.channels.map((c) => ({
    id: c.id,
    label: `Subchannel ${c.id.toUpperCase()}`,
    busy: v.finishNs > 0 ? c.busyNs / v.finishNs : 0,
    text: `${c.lines.toLocaleString("en-US")} lines, ${c.busyNs.toLocaleString("en-US")} ns`,
  }));
}

export function summary(v: ModuleVerdict): string {
  return `${v.deliveredGbs} of ${v.peakGbs} GB/s (${Math.round(v.ofPeak * 100)}%)`;
}
