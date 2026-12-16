// What the pair's upgrade looks like on the map, as plain numbers: member pips,
// the delay-restore clock, version badges and the capacity bar. Pure, so it is
// tested under Node (test/fabricGlyphs.test.ts) and FabricView only draws it.
// Every figure comes from the trace and the served arithmetic.
import type { Arithmetic, FabricState } from "./types";

export const LEAF_A = "leaf-a";
export const LEAF_B = "leaf-b";

export type Pip = "on" | "off";

// One pip per leaf on a drawn bond: filled while that leaf forwards. Every
// server is cabled the same way, so every drawn bond reads the same.
export function memberPips(state: FabricState): { leafA: Pip; leafB: Pip } {
  // Before the bonds negotiate there are no members, whatever the leaves do.
  const pip = (leaf: string): Pip =>
    state.bondMembersUp > 0 && state.leavesForwarding.includes(leaf) ? "on" : "off";
  return { leafA: pip(LEAF_A), leafB: pip(LEAF_B) };
}

// How many real bonds each drawn one stands for.
export function bondsPerDrawn(servers: number, drawn: number): number {
  return drawn > 0 ? Math.round(servers / drawn) : 0;
}

// A leaf is waiting out delay-restore when it is up, not forwarding, and the
// bonds already run on the other leaf (at first boot nothing forwards).
function holding(state: FabricState, leaf: string): boolean {
  return (
    // With the interconnect down the secondary is shut on purpose, not timing.
    state.vltiUp !== false &&
    state.bondMembersUp > 0 &&
    state.leavesUp.includes(leaf) &&
    !state.leavesForwarding.includes(leaf)
  );
}

export interface RestoreClock {
  leaf: string;
  fraction: number;
  secondsLeft: number;
}

export function restoreClock(
  trace: FabricState[],
  cursor: number,
  delaySeconds: number,
): RestoreClock | null {
  const now = trace[cursor];
  if (!now || delaySeconds <= 0) return null;
  const leaf = [LEAF_A, LEAF_B].find((id) => holding(now, id));
  if (!leaf) return null;
  let first = cursor;
  while (first > 0 && holding(trace[first - 1], leaf)) first -= 1;
  const waited = now.elapsedSeconds - trace[first].elapsedSeconds;
  const secondsLeft = Math.max(0, Math.min(delaySeconds, delaySeconds - waited));
  return { leaf, fraction: secondsLeft / delaySeconds, secondsLeft };
}

export function versionBadges(trace: FabricState[], cursor: number): Record<string, string> {
  const versions = trace[cursor]?.leafVersions ?? {};
  return Object.fromEntries(Object.entries(versions).map(([leaf, v]) => [leaf, `v${v}`]));
}

export function capacityBar(
  state: FabricState,
  arithmetic: Arithmetic,
): { fraction: number; label: string } {
  // Two leaves, every server port: the capacity of the whole pair.
  const full = 2 * arithmetic.serverPorts * arithmetic.serverPortGbps;
  const gbps = state.serverFacingGbps;
  return {
    fraction: full > 0 ? gbps / full : 0,
    label: `${gbps.toLocaleString("en-US")} of ${full.toLocaleString("en-US")} Gb/s to servers`,
  };
}

export interface LinkMarks {
  vltiDown: boolean;
  heartbeatDown: boolean;
  // Leaves whose server ports are shut because the interconnect is gone.
  shut: string[];
  // Both leaves, when each claims to be primary.
  dualPrimary: string[];
}

// The failure traces' extra marks. The upgrade trace carries none of the
// fields, so nothing is marked there.
export function linkMarks(state: FabricState): LinkMarks {
  const leaves = [LEAF_A, LEAF_B];
  const vltiDown = state.vltiUp === false;
  return {
    vltiDown,
    heartbeatDown: state.heartbeatUp === false,
    shut: vltiDown ? leaves.filter((id) => !state.leavesForwarding.includes(id)) : [],
    dualPrimary: state.leavesClaimingPrimary === 2 ? leaves : [],
  };
}
