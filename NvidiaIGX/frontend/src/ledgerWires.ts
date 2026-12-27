// The two ledgers, laid on the board's wires (DCI-346). Pure: no React, no
// fetch, no number of its own. Everything here is read from the anatomy's
// links, the ledgers and the trace the backend already sends.
//
// Where a ledger line goes. A line names a trace phase; that step lights some
// parts of the path. The line's milliseconds were spent getting the path's
// front that far, so the tag sits on the wire INTO the furthest part of the
// path that step lights. A stage done by the first part alone (capture, in
// the camera) has no wire into it and sits on that part.
//
// When a tag is bright. By milliseconds, not by step: a line is done once
// the trace's own running total has reached the ledger's running total at
// that line. So the bright tags always add up to a ledger prefix, and where
// the trace stops on a stage boundary they add up to the trace's own total.

import type { LedgerLine } from "./types";

export interface Pair {
  source: string;
  target: string;
}

// The fields of a trace step this module reads.
export interface StepLike {
  phase: string;
  activeRegions: string[];
  hungRegions?: string[];
  glassToGlassMs: number;
  stopLatencyMs: number;
}

export type Place =
  | { kind: "wire"; source: string; target: string }
  | { kind: "region"; id: string };

export interface PlacedLine {
  line: LedgerLine;
  // Null when no step of any trace given lights a part of the path.
  place: Place | null;
  // Position among the lines that share this place (0 first).
  slot: number;
}

// The parts of a path in order, from a set of directed pairs: start at the
// part nothing leads into and follow the pairs. An empty list if the pairs
// are not one chain.
export function pathOf(pairs: readonly Pair[]): string[] {
  if (pairs.length === 0) return [];
  const next = new Map<string, string>();
  const targets = new Set<string>();
  for (const p of pairs) {
    if (next.has(p.source)) return [];
    next.set(p.source, p.target);
    targets.add(p.target);
  }
  const heads = [...next.keys()].filter((s) => !targets.has(s));
  if (heads.length !== 1) return [];
  const path = [heads[0]];
  while (next.has(path[path.length - 1]) && path.length <= pairs.length) {
    path.push(next.get(path[path.length - 1]) as string);
  }
  return path.length === pairs.length + 1 ? path : [];
}

// The stop's path: each safety action's parts in order, then the machine.
export function stopPairs(
  actions: readonly { path: string[] }[],
  machineId: string | null,
): Pair[] {
  const seen = new Map<string, Pair>();
  for (const action of actions) {
    const path = machineId ? [...action.path, machineId] : action.path;
    for (let i = 0; i + 1 < path.length; i++) {
      seen.set(`${path[i]}>${path[i + 1]}`, { source: path[i], target: path[i + 1] });
    }
  }
  return [...seen.values()];
}

// Each ledger line's place on the path. `traces` are searched in order for a
// step with the line's phase: a failure scenario's trace first, then the
// default trace for the frame stages the scenario does not replay.
export function placeLines(
  ledger: readonly LedgerLine[],
  path: readonly string[],
  traces: readonly (readonly StepLike[])[],
): PlacedLine[] {
  const counts = new Map<string, number>();
  return ledger.map((line) => {
    let step: StepLike | undefined;
    for (const t of traces) {
      step = t.find((s) => s.phase === line.phase);
      if (step) break;
    }
    let place: Place | null = null;
    if (step) {
      const lit = new Set(step.activeRegions);
      let front = -1;
      path.forEach((id, i) => {
        if (lit.has(id)) front = i;
      });
      if (front === 0) place = { kind: "region", id: path[0] };
      else if (front > 0) place = { kind: "wire", source: path[front - 1], target: path[front] };
    }
    const key = place ? placeKey(place) : "";
    const slot = counts.get(key) ?? 0;
    counts.set(key, slot + 1);
    return { line, place, slot };
  });
}

export function placeKey(place: Place): string {
  return place.kind === "wire" ? `${place.source}>${place.target}` : place.id;
}

// The ledger lines one wire carries (none for a wire no stage ends on, and
// none for a `monitors` or `manages` link, which is on no path).
export function wireStages(placed: readonly PlacedLine[], link: Pair): LedgerLine[] {
  return placed
    .filter(
      (p) => p.place?.kind === "wire" && p.place.source === link.source && p.place.target === link.target,
    )
    .map((p) => p.line);
}

export function ledgerTotal(ledger: readonly LedgerLine[]): number {
  return ledger.reduce((sum, l) => sum + l.ms, 0);
}

// The furthest a running total has got by the cursor. The frame total falls
// back when the next frame starts; a stage that has run stays run.
export function ranMs(
  trace: readonly StepLike[],
  cursor: number,
  field: "glassToGlassMs" | "stopLatencyMs",
): number {
  let best = 0;
  for (let i = 0; i <= cursor && i < trace.length; i++) best = Math.max(best, trace[i][field]);
  return best;
}

// One flag per ledger line: has it run once `ms` of its ledger have passed?
export function tagStates(ledger: readonly LedgerLine[], ms: number): boolean[] {
  let cum = 0;
  return ledger.map((l) => {
    cum += l.ms;
    return ms >= cum;
  });
}

// The milliseconds on the bright tags.
export function brightMs(ledger: readonly LedgerLine[], ms: number): number {
  const done = tagStates(ledger, ms);
  return ledger.reduce((sum, l, i) => sum + (done[i] ? l.ms : 0), 0);
}

export interface Ruler {
  // Whether the stop clock has started at this step.
  started: boolean;
  // Approach distance so far: stop latency times the approach speed.
  mm: number;
  // The part of `mm` spent waiting for the timeout (the ledger's first line).
  waitMm: number;
  // The whole stop ledger at that speed, and the wait's share of it.
  totalMm: number;
  totalWaitMm: number;
  complete: boolean;
}

// The ruler under the machine. `kMmPerMs` is the approach speed the backend
// publishes (GET /api/heartbeat, kMmPerS / 1000). The wait is the stop
// ledger's first line: on both traces that is the timeout running out.
export function rulerMm(
  state: StepLike | null,
  stopLedger: readonly LedgerLine[],
  kMmPerMs: number,
): Ruler {
  const total = ledgerTotal(stopLedger);
  const wait = stopLedger.length > 0 ? stopLedger[0].ms : 0;
  const ms = state ? state.stopLatencyMs : 0;
  return {
    started: state !== null && (ms > 0 || (state.hungRegions?.length ?? 0) > 0),
    mm: ms * kMmPerMs,
    waitMm: Math.min(ms, wait) * kMmPerMs,
    totalMm: total * kMmPerMs,
    totalWaitMm: wait * kMmPerMs,
    complete: total > 0 && ms >= total,
  };
}

// What a screen reader is told about the overlay, one sentence per path.
export function describeLedgers(
  frame: readonly LedgerLine[],
  frameMs: number,
  stop: readonly LedgerLine[],
  stopMs: number,
  ruler: Ruler | null,
): string {
  const list = (ledger: readonly LedgerLine[], ms: number) => {
    const done = tagStates(ledger, ms);
    return ledger
      .map((l, i) => `${l.label}, ${l.ms} milliseconds, ${done[i] ? "done" : "not yet"}`)
      .join("; ");
  };
  const parts = [
    `Frame path: ${list(frame, frameMs)}. ${brightMs(frame, frameMs)} of ${ledgerTotal(frame)} milliseconds to the display glass.`,
    `Stop path: ${list(stop, stopMs)}. ${brightMs(stop, stopMs)} of ${ledgerTotal(stop)} milliseconds to torque off.`,
  ];
  if (ruler && ruler.started) {
    parts.push(
      `At the illustrative approach speed a hand can come ${ruler.mm} of ${ruler.totalMm} millimetres closer, ${ruler.waitMm} of them while the timeout runs.`,
    );
  }
  return parts.join(" ");
}

export interface Pt {
  x: number;
  y: number;
}
export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// Where on a wire its tag is centred: the middle of the longest stretch no
// other part covers. Parts are drawn over the wires, so the middle of a wire
// that passes behind one (GPU to RTX card, behind memory) is not on show.
export function tagPoint(from: Pt, to: Pt, covers: readonly Box[], samples = 60): Pt {
  const at = (t: number): Pt => ({ x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t });
  const hidden = (p: Pt) =>
    covers.some((b) => p.x > b.x && p.x < b.x + b.w && p.y > b.y && p.y < b.y + b.h);
  let best: [number, number] | null = null;
  let start: number | null = null;
  for (let i = 0; i <= samples + 1; i++) {
    const free = i <= samples && !hidden(at(i / samples));
    if (free && start === null) start = i;
    if (!free && start !== null) {
      if (best === null || i - 1 - start > best[1] - best[0]) best = [start, i - 1];
      start = null;
    }
  }
  return best === null ? at(0.5) : at((best[0] + best[1]) / 2 / samples);
}
