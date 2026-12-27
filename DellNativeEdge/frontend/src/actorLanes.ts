import type { OnboardPhase } from "./types";

// DCI-261. Who does each step of a trace, and for how long. Pure: the lane is
// a function of the phase, so nothing is stored in the trace for it.

export type Lane = "site" | "device" | "orchestrator" | "office";

// null: nobody is acting. "crated" is before anyone arrives and "managed" is
// the steady state, drawn as a thin line rather than a chip.
export const ACTOR: Record<OnboardPhase, Lane | null> = {
  crated: null,
  power: "site",
  attest: "device",
  quarantine: "device",
  onboard: "orchestrator",
  provision: "orchestrator",
  blueprint: "orchestrator",
  workload: "orchestrator",
  managed: null,
  replace: "site",
  // Covers the replacement's own attestation too: the trace keeps it as one step.
  recovered: "orchestrator",
  looking: "device",
  // Three devices are being provisioned while the fourth keeps asking.
  waiting: "orchestrator",
  // An administrator loads the voucher, away from the site.
  registered: "office",
  proving: "device",
  claimed: "orchestrator",
};

// A jump longer than this is waiting, not work: the axis breaks there.
export const GAP_S = 3_600;

export interface TimedStep {
  phase: OnboardPhase;
  elapsedSeconds: number;
}

export interface Chip {
  lane: Lane;
  start: number;
  end: number;
  step: number;
  phase: OnboardPhase;
  // Follows a gap: the trace says when the act happened, not how long it took.
  instant: boolean;
}

function laneOf(trace: TimedStep[], i: number): Lane | null {
  const { phase } = trace[i];
  // With a late device the trace folds its provisioning, blueprint and
  // workloads into "managed", so that step is work and not steady state.
  if (phase === "managed" && trace[i - 1]?.phase === "claimed") {
    return "orchestrator";
  }
  return ACTOR[phase];
}

export function laneChips(trace: TimedStep[]): Chip[] {
  const chips: Chip[] = [];
  for (let i = 1; i < trace.length; i++) {
    const lane = laneOf(trace, i);
    if (lane === null) continue;
    const end = trace[i].elapsedSeconds;
    const prev = trace[i - 1].elapsedSeconds;
    const instant = end - prev > GAP_S;
    chips.push({
      lane,
      start: instant ? end : prev,
      end,
      step: i,
      phase: trace[i].phase,
      instant,
    });
  }
  return chips;
}

// The stretch after the last workload step in which nobody has to act.
export function steadySpan(
  trace: TimedStep[],
): { start: number; end: number; step: number } | null {
  const i = trace.findIndex((s) => s.phase === "managed");
  if (i < 1 || laneOf(trace, i) !== null) return null;
  return {
    start: trace[i - 1].elapsedSeconds,
    end: trace[i].elapsedSeconds,
    step: i,
  };
}

export interface Segment {
  start: number;
  end: number;
  // Seconds skipped just before this segment; 0 for the first.
  gapBefore: number;
}

export function axis(trace: TimedStep[]): Segment[] {
  if (trace.length === 0) return [];
  const first = trace[0].elapsedSeconds;
  const segments: Segment[] = [{ start: first, end: first, gapBefore: 0 }];
  for (const { elapsedSeconds: t } of trace.slice(1)) {
    const last = segments[segments.length - 1];
    if (t - last.end > GAP_S) {
      segments.push({ start: t, end: t, gapBefore: t - last.end });
    } else {
      last.end = t;
    }
  }
  return segments;
}

export function laneTotals(chips: Chip[]): Record<Lane, number> {
  const totals: Record<Lane, number> = {
    site: 0,
    device: 0,
    orchestrator: 0,
    office: 0,
  };
  for (const c of chips) totals[c.lane] += c.end - c.start;
  return totals;
}
