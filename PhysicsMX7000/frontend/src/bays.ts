// What is in each of the eight bays at one moment of a run: the configured
// sleds with the pull-sled and insert-sled events replayed up to that tick.
// The same replay the engine does, pure so node can test it.
import type { SimEvent, SledConfig } from "./types";

export interface Bay {
  kind: SledConfig["kind"];
  /** An empty bay with no blank: a hole the shared fans draw through. */
  open: boolean;
  /** A sled was pulled from this bay and can go back in. */
  pulled: boolean;
}

export function baysAt(sleds: SledConfig[], events: SimEvent[], t: number): Bay[] {
  const now: SledConfig[] = Array.from(
    { length: 8 },
    (_, i) => sleds[i] ?? { kind: "empty", cpuTdpW: 205, dimms: 16, drives: 2 },
  );
  const out = new Map<number, SledConfig>();
  // Array sort is stable, so two events on one tick keep their order.
  for (const e of [...events].sort((a, b) => a.atS - b.atS)) {
    const i = e.index;
    if (e.atS > t || i == null || i < 0 || i >= 8) continue;
    if (e.action === "pull-sled") {
      if (now[i].kind !== "empty") out.set(i, now[i]);
      now[i] = { ...now[i], kind: "empty", blank: e.value === 1 };
    } else if (e.action === "insert-sled") {
      const sled = out.get(i);
      if (sled) {
        now[i] = sled;
        out.delete(i);
      }
    }
  }
  return now.map((s, i) => ({
    kind: s.kind,
    open: s.kind === "empty" && s.blank === false,
    pulled: out.has(i),
  }));
}
