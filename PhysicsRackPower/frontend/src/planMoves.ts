// DCI-069: what the planner panel asks for and how it names the answer, with
// no DOM, so it can be checked under node (test/planMoves.test.ts). The plan
// itself is computed by the backend's pure planner (POST /api/plan).
import type { Phase, PlanRung, RackConfig, Scenario, ShedPlan, SimEvent } from "./types";

/**
 * The scenario as it stands at trace second `t`: every slot on the phase and
 * at the watts it has now, with only the events still to come. Sent to the
 * planner, this plans from the present layout and stays under the line
 * through every load change still scheduled. At t = 0 of a scenario with no
 * earlier events it is the scenario itself.
 */
export function scenarioFromNow(scenario: Scenario, t: number): Scenario {
  const loads = scenario.config.loads.map((ld) => ({ ...ld }));
  const ordered = [...scenario.events].sort((a, b) => a.atS - b.atS);
  const future: SimEvent[] = [];
  for (const e of ordered) {
    if (e.atS > t) {
      future.push(e);
      continue;
    }
    if (e.index == null || e.index < 0 || e.index >= loads.length) continue;
    if (e.action === "move-load" && e.phase) loads[e.index].phase = e.phase;
    if (e.action === "set-load" && e.value != null) {
      loads[e.index].powerW = Math.max(0, e.value);
    }
  }
  // Events in the order they were given, so the body matches a guided
  // scenario's own body at t = 0 (the hosted site has that answer saved).
  const kept = scenario.events.filter((e) => future.includes(e));
  return { ...scenario, config: { ...scenario.config, loads }, events: kept };
}

/** The same layout with nothing scheduled: the plan for the watts drawn now. */
export function withoutEvents(scenario: Scenario): Scenario {
  return { ...scenario, events: [] };
}

/** TI-046: the events that carry out a shed plan: re-plug, then pull. */
export function shedEvents(shed: ShedPlan, t: number): SimEvent[] {
  return [
    ...shed.moves.map(([index, , to]) => ({
      atS: t, action: "move-load" as const, index, phase: to,
    })),
    ...shed.removed.map((index) => ({
      atS: t, action: "set-load" as const, index, value: 0,
    })),
  ];
}

export function describeShed(shed: ShedPlan, config: RackConfig): string {
  const name = (i: number) => config.loads[i]?.label ?? `slot ${i + 1}`;
  const off = shed.removed.length === 0
    ? "no server has to leave the rack"
    : `take ${shed.removed.map(name).join(", ")} off the rack`;
  const moves = shed.moves.map((m) => describeMove(m, config));
  const text = [off, ...moves].join(", ");
  return text.charAt(0).toUpperCase() + text.slice(1) + ".";
}

/** move-load events that carry out a rung at trace second `t`. */
export function rungEvents(rung: PlanRung, t: number): SimEvent[] {
  return rung.moves.map(([index, , to]) => ({
    atS: t,
    action: "move-load" as const,
    index,
    phase: to,
  }));
}

export function describeMove(
  move: [number, Phase, Phase],
  config: RackConfig,
): string {
  const [index, from, to] = move;
  const label = config.loads[index]?.label ?? `slot ${index + 1}`;
  return `move ${label} from ${from} to ${to}`;
}

export function rungTitle(rung: PlanRung): string {
  const n = rung.moves.length;
  if (n === 0) return "As it stands";
  return n === 1 ? "1 move" : `${n} moves`;
}

/** Scripted moves still to come; they will fire after a plan is applied. */
export function scriptedMovesAhead(scenario: Scenario, t: number): number {
  return scenario.events.filter((e) => e.action === "move-load" && e.atS > t).length;
}

export function samePlan(a: PlanRung[], b: PlanRung[]): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

const amps = (a: number) => `${a.toFixed(2)} A`;

/** The ladder in one sentence, for the top of the panel. */
export function ladderSummary(rungs: PlanRung[]): string {
  if (rungs.length === 0) return "";
  const first = rungs[0];
  const last = rungs[rungs.length - 1];
  if (!rungs.some((r) => r.feasible)) {
    return "No set of moves holds every phase under the 80% line.";
  }
  if (rungs.length === 1) {
    return `Nothing to move: no layout of these servers puts less than ${amps(first.neutralAmps)} in the neutral.`;
  }
  const parts: string[] = [];
  const clear = rungs.find((r) => r.feasible)!;
  if (!first.feasible) {
    const n = clear.moves.length;
    parts.push(`${n === 1 ? "1 move clears" : `${n} moves clear`} the 80% line`);
  }
  if (last.neutralAmps < first.neutralAmps) {
    const n = last.moves.length;
    parts.push(
      `${n === 1 ? "1 move cuts" : `${n} moves cut`} the neutral from ${amps(first.neutralAmps)} to ${amps(last.neutralAmps)}`,
    );
  }
  parts.push("more moves buy nothing");
  const text = parts.join("; ");
  return text.charAt(0).toUpperCase() + text.slice(1) + ".";
}
