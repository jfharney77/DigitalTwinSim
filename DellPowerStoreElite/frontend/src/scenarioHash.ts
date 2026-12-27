// DCI-314: which trace the join page plays, read from the hash.
//   #step=N · #phase=<name> · #scenario=<id> · #scenario=<id>&step=N ·
//   #scenario=<id>&phase=<name> · #scenario=paced-copy&share=N (the copy's
//   percent of the prior array; the floor's cap when left out)
// The default scenario writes no `scenario=` part, so every link that
// existed before still reads the default trace.

export const DEFAULT_SCENARIO = "live-join";
export const PACED_SCENARIO = "paced-copy";

export function hashParams(hash: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of hash.replace(/^#/, "").split("&")) {
    const m = part.match(/^(step|phase|scenario|share)=([a-z0-9_-]+)$/i);
    if (m) out[m[1]] = m[2];
  }
  return out;
}

export function scenarioFromHash(hash: string): string {
  return hashParams(hash).scenario ?? DEFAULT_SCENARIO;
}

// The copy share a paced link asks for, or null for the cap. The backend
// refuses a share outside its range.
export function shareFromHash(hash: string): number | null {
  const p = hashParams(hash);
  if (p.scenario !== PACED_SCENARIO || !/^\d+$/.test(p.share ?? "")) return null;
  return Number(p.share);
}

// The starting cursor a hash asks for, or null when it names neither a step
// nor a known phase.
export function initialStep(
  hash: string,
  states: { phase: string }[],
): number | null {
  if (states.length === 0) return null;
  const p = hashParams(hash);
  if (p.step !== undefined && /^\d+$/.test(p.step)) {
    return Math.min(Number(p.step), states.length - 1);
  }
  if (p.phase !== undefined) {
    const i = states.findIndex((s) => s.phase === p.phase);
    return i >= 0 ? i : null;
  }
  return null;
}

// The hash for a chosen scenario: nothing for the default.
export function scenarioHash(id: string, share: number | null = null): string {
  if (id === DEFAULT_SCENARIO) return "";
  const tail = id === PACED_SCENARIO && share !== null ? `&share=${share}` : "";
  return `#scenario=${id}${tail}`;
}
