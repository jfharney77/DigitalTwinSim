// The pure half of TurboPanel: split a turbo run into stretches that share one
// binding limiter, so each can be stroked in its own colour.

export type TurboBinding = "demand" | "turbo" | "budget" | "thermal" | "rail" | "supply";

export interface TurboSample {
  seconds: number;
  powerW: number;
  averageW: number;
  heatsinkC: number;
  junctionC: number;
  binding: TurboBinding;
}

export interface TurboSegment {
  binding: TurboBinding;
  points: TurboSample[];
}

export const BINDING_LABEL: Record<TurboBinding, string> = {
  demand: "nothing: the work asks for less",
  turbo: "maximum turbo power (PL2)",
  budget: "the turbo budget (PL1)",
  thermal: "the heatsink",
  rail: "the supply rail",
  supply: "the power supply's total",
};

/**
 * One segment per unbroken run of a binding. Each segment but the last also
 * carries the first sample of the next, so the line has no gap and the step
 * down is drawn in the colour of the limiter that was ending.
 */
export function bindingSegments(samples: TurboSample[]): TurboSegment[] {
  const out: TurboSegment[] = [];
  for (const s of samples) {
    const last = out[out.length - 1];
    if (last && last.binding === s.binding) {
      last.points.push(s);
    } else {
      last?.points.push(s);
      out.push({ binding: s.binding, points: [s] });
    }
  }
  return out;
}
