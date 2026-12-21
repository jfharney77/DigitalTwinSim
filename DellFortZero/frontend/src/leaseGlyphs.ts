// The lease and the evidence, as marks on the pillar map (DCI-341). Pure: no
// React, no fetch, and no number of its own. Confidence, the lease and the
// check count are the trace's counters; the sizes are the anatomy's units.
//
// Nothing here is a boundary. The strip is a bar beside the policy engine,
// the lease bar and the breach badge sit inside one pillar each, and no mark
// spans from one block to another (overlayBoxes is what the test measures).

// The fields of a trace step this module reads.
export interface StepLike {
  phase?: string;
  activeRegions: string[];
  trustScore: number;
  resourcesReachable: number;
  verifications: number;
  trustTtlSeconds: number;
  elapsedSeconds: number;
}

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Notch {
  // The confidence the engine had reached, and the step it reached it on.
  score: number;
  step: number;
  // Pillars that started giving evidence since the notch before this one.
  pillars: string[];
  // True when every pillar is lit on that step.
  all: boolean;
}

// One notch per step where confidence rose, up to and including `upTo`,
// naming the pillars that joined since the last rise. A return to zero
// (the lease ran out) clears them: the next request starts from nothing.
export function confidenceNotches(
  trace: readonly StepLike[],
  upTo: number,
  pillarIds: readonly string[],
): Notch[] {
  const isPillar = new Set(pillarIds);
  let notches: Notch[] = [];
  let seen = new Set<string>();
  let fresh: string[] = [];
  let prev = 0;
  for (let i = 0; i <= upTo && i < trace.length; i++) {
    const s = trace[i];
    for (const id of s.activeRegions) {
      if (isPillar.has(id) && !seen.has(id)) {
        seen.add(id);
        fresh.push(id);
      }
    }
    if (s.trustScore > prev) {
      const lit = new Set(s.activeRegions);
      notches.push({
        score: s.trustScore,
        step: i,
        pillars: fresh,
        all: pillarIds.length > 0 && pillarIds.every((id) => lit.has(id)),
      });
      fresh = [];
    } else if (s.trustScore === 0 && prev > 0) {
      notches = [];
      seen = new Set();
      fresh = [];
    }
    prev = s.trustScore;
  }
  return notches;
}

export function notchLabel(n: Notch, pillarCount: number): string {
  return `${n.score} ${n.all ? `all ${pillarCount} pillars` : n.pillars.join(", ")}`;
}

// The step the grant begins on: the first with a lease running. -1 if none.
export function grantStep(trace: readonly StepLike[]): number {
  return trace.findIndex((s) => s.trustTtlSeconds > 0);
}

// The pillars the grant step lights: where the grant's evidence came from.
export function grantedPillars(trace: readonly StepLike[], pillarIds: readonly string[]): string[] {
  const g = grantStep(trace);
  if (g < 0) return [];
  const lit = new Set(trace[g].activeRegions);
  return pillarIds.filter((id) => lit.has(id));
}

export interface Lease {
  // Seconds left over the lifetime at the grant; 0 outside a grant.
  fraction: number;
  ttl: number;
  ttlAtGrant: number;
  // Verifications since the grant, and the seconds they took.
  ticks: number;
  elapsed: number;
  // Seconds between checks (elapsed / ticks); null before the first.
  every: number | null;
  // The confidence the engine ruled at.
  ruledAt: number;
}

export function leaseBar(trace: readonly StepLike[], cursor: number): Lease | null {
  const g = grantStep(trace);
  const s = trace[cursor];
  if (g < 0 || !s || cursor < g) return null;
  const at = trace[g];
  const ticks = s.verifications - at.verifications;
  const elapsed = s.elapsedSeconds - at.elapsedSeconds;
  return {
    fraction: at.trustTtlSeconds > 0 ? s.trustTtlSeconds / at.trustTtlSeconds : 0,
    ttl: s.trustTtlSeconds,
    ttlAtGrant: at.trustTtlSeconds,
    ticks,
    elapsed,
    every: ticks > 0 ? elapsed / ticks : null,
    ruledAt: at.trustScore,
  };
}

export function leaseLabel(l: Lease): string {
  return `Lease ${l.ttl} of ${l.ttlAtGrant} seconds, ${l.ticks} ${l.ticks === 1 ? "check" : "checks"} so far`;
}

export function confidenceLabel(s: StepLike): string {
  return `Confidence ${s.trustScore} %, ${reachableText(s)}`;
}

export function reachableText(s: StepLike): string {
  if (s.resourcesReachable === 0) return "nothing reachable";
  return `${s.resourcesReachable} ${s.resourcesReachable === 1 ? "resource" : "resources"} reachable`;
}

// The badge on the network pillar: an intruder holds a position there, and
// the count is the trace's own. Null when there is nobody inside.
export function breachTag(s: StepLike | null, breached: boolean, networkLit: boolean): string | null {
  if (!s || !breached || !networkLit) return null;
  return `inside, ${s.resourcesReachable} reachable`;
}

// --- Geometry, in the anatomy's own units (no margin) ---

export const STRIP_W = 1.2;
export const LEASE_H = 0.5;

// The confidence strip: beside the engine, as tall as the engine.
export function stripBox(policy: Box): Box {
  return { x: policy.x + policy.w + 0.6, y: policy.y, w: STRIP_W, h: policy.h };
}

// The lease track: along the bottom, inside the pillar.
export function leaseTrack(pillar: Box): Box {
  return { x: pillar.x + 1.2, y: pillar.y + pillar.h - 1.3, w: pillar.w - 2.4, h: LEASE_H };
}

// The breach badge: inside the pillar, above its bottom edge.
export function badgeBox(pillar: Box, text: string, fontSize: number): Box {
  const w = Math.min(pillar.w - 2.4, text.length * fontSize * 0.6 + 3.4);
  return { x: pillar.x + (pillar.w - w) / 2, y: pillar.y + pillar.h - 3.4, w, h: 2.4 };
}

// Where the ticks stand on the track: the elapsed part is on the left, one
// tick per check, evenly spaced; the part still to run is on the right.
export function tickXs(track: Box, lease: Lease): number[] {
  const spent = track.w * (1 - lease.fraction);
  return Array.from({ length: lease.ticks }, (_, i) => track.x + (spent * (i + 0.5)) / lease.ticks);
}

// Every box an overlay draws at one step, for the no-perimeter check.
export function overlayBoxes(
  regions: readonly (Box & { id: string; kind: string })[],
  trace: readonly StepLike[],
  cursor: number,
  breached: boolean,
): Box[] {
  const out: Box[] = [];
  const policy = regions.find((r) => r.kind === "policy");
  const pillarIds = regions.filter((r) => r.kind !== "policy").map((r) => r.id);
  if (policy) out.push(stripBox(policy));
  const lease = leaseBar(trace, cursor);
  if (lease && lease.fraction > 0) {
    for (const id of grantedPillars(trace, pillarIds)) {
      const r = regions.find((x) => x.id === id);
      if (r) out.push(leaseTrack(r));
    }
  }
  const s = trace[cursor] ?? null;
  const network = regions.find((r) => r.kind === "network");
  if (network && s) {
    const tag = breachTag(s, breached, s.activeRegions.includes(network.id));
    if (tag) out.push(badgeBox(network, tag, 1.2));
  }
  return out;
}
