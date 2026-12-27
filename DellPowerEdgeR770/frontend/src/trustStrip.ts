// DCI-256: the trust-gate strip's arithmetic. Pure: the power-on trace in,
// segments, marks and x positions out. No time or watt is typed here;
// TrustStrip.tsx only draws what this returns.
import type { PowerOnState } from "./types";

export type StripState = Pick<
  PowerOnState,
  | "elapsedSeconds"
  | "scmWatts"
  | "hostWatts"
  | "peripheralWatts"
  | "firmwareVerified"
  | "modulesIdentified"
>;

export interface StripSegment {
  step: number;
  t0: number;
  t1: number;
  scm: number;
  host: number;
  peripheral: number;
}

export interface TrustStripData {
  // A step's values hold from its own time to the next step's.
  segments: StripSegment[];
  end: number;
  scmStart: number; // first step with management watts
  gate: number; // first step with the firmware verified
  inventory: number; // first step with every module identified
  firstHost: number; // first step with host watts
  aloneSeconds: number; // management card drawing, host not
  darkSeconds: number; // verified, host still at 0 W
  moduleCount: number;
  scmMax: number;
  mainMax: number; // host plus peripherals, stacked
}

function firstTime(trace: StripState[], what: string, when: (s: StripState) => boolean): number {
  const hit = trace.find(when);
  if (!hit) throw new Error(`trust strip: no step has ${what}`);
  return hit.elapsedSeconds;
}

export function trustStrip(trace: StripState[]): TrustStripData {
  if (trace.length < 2) throw new Error("trust strip: the trace needs two steps or more");
  for (let i = 1; i < trace.length; i++) {
    if (trace[i].elapsedSeconds <= trace[i - 1].elapsedSeconds)
      throw new Error(`trust strip: the clock does not advance at step ${i}`);
  }
  const moduleCount = Math.max(...trace.map((s) => s.modulesIdentified));
  const scmStart = firstTime(trace, "management watts", (s) => s.scmWatts > 0);
  const gate = firstTime(trace, "verified firmware", (s) => s.firmwareVerified);
  const inventory = firstTime(
    trace,
    "identified modules",
    (s) => moduleCount > 0 && s.modulesIdentified === moduleCount,
  );
  const firstHost = firstTime(trace, "host watts", (s) => s.hostWatts > 0);
  if (firstHost <= gate)
    throw new Error(`trust strip: host draws at ${firstHost} s, not after the gate at ${gate} s`);
  return {
    segments: trace.slice(0, -1).map((s, i) => ({
      step: i,
      t0: s.elapsedSeconds,
      t1: trace[i + 1].elapsedSeconds,
      scm: s.scmWatts,
      host: s.hostWatts,
      peripheral: s.peripheralWatts,
    })),
    end: trace[trace.length - 1].elapsedSeconds,
    scmStart,
    gate,
    inventory,
    firstHost,
    aloneSeconds: firstHost - scmStart,
    darkSeconds: firstHost - gate,
    moduleCount,
    scmMax: Math.max(...trace.map((s) => s.scmWatts)),
    mainMax: Math.max(...trace.map((s) => s.hostWatts + s.peripheralWatts)),
  };
}

// Drawing box, in the strip's own units.
export const STRIP = { width: 1000, height: 330, left: 160, right: 980 };

export function xAt(t: number, end: number): number {
  return STRIP.left + (t / end) * (STRIP.right - STRIP.left);
}

/** Axis ticks: whole minutes up to the end of the trace. */
export function minuteTicks(end: number): number[] {
  return Array.from({ length: Math.floor(end / 60) + 1 }, (_, i) => i * 60);
}

export function stripSummary(d: TrustStripData): string {
  return (
    `The DC-SCM draws power alone for ${d.aloneSeconds} s. ` +
    `The firmware is verified at ${d.gate} s, all ${d.moduleCount} modules are identified at ` +
    `${d.inventory} s, and the host first draws at ${d.firstHost} s, ` +
    `${d.darkSeconds} s after it was verified.`
  );
}
