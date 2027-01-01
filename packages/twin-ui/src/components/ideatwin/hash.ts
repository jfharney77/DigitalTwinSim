// The address of the trace page: /#step=N, /#phase=<name>, and the reader's
// what-if choices as /#if=1-0-2 or /#step=N&if=1-0-2. Pure, so node can test it.
import type { IdeaWhatIf } from "./types";

/** The step a link names, or null. A step past the end is the last one. */
export function stepFromHash(hash: string, states: readonly { phase: string }[]): number | null {
  if (states.length === 0) return null;
  const step = hash.match(/^#step=(\d+)(?:&|$)/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = hash.match(/^#phase=([a-z0-9_-]+)(?:&|$)/i);
  const i = phase ? states.findIndex((s) => s.phase === phase[1]) : -1;
  return i >= 0 ? i : null;
}

/** The what-if choices a link names, or null when it names none that exist. */
export function picksFromHash(hash: string, whatIf: IdeaWhatIf | null | undefined): number[] | null {
  const key = hash.match(/[#&]if=(\d+(?:-\d+)*)(?:&|$)/)?.[1];
  return key && whatIf?.cells.some((c) => c.key === key) ? key.split("-").map(Number) : null;
}

export const defaultPicks = (whatIf: IdeaWhatIf): number[] => whatIf.knobs.map((k) => k.default);

/** The address that opens on this step and these choices; choices left as they came are not written. */
export function hashFor(step: number, picks: readonly number[], whatIf: IdeaWhatIf): string | null {
  const key = picks.join("-");
  return key === defaultPicks(whatIf).join("-") ? null : `#step=${step}&if=${key}`;
}
