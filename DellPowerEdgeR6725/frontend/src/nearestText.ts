import type { Move } from "./types";

// The words for one move of GET /api/nearest. Every number is the move's own:
// a table cell, or the difference of two counts the backend already took.

const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

// What the move changes, as the line's heading.
export function moveHeading(m: Move): string {
  const parts: string[] = [];
  if (m.changes.includes("cpu")) parts.push("processor");
  if (m.changes.includes("chassis")) parts.push("chassis");
  if (m.changes.includes("class")) parts.push("room class");
  if (parts.length === 0) return "This order";
  if (parts.length === 1) return `Change the ${parts[0]}`;
  return `Change the ${parts.slice(0, -1).join(", ")} and the ${parts[parts.length - 1]}`;
}

// The order the move lands on.
export function moveOrder(m: Move): string {
  return `EPYC ${m.cpuModel} (${m.cpuCores} cores, ${m.cpuTdpWatts} W) in ${m.chassisLabel} at ${m.ashrae}`;
}

// What the move costs or gains against the order asked about. `classMaxC` is
// that order's class maximum, so a capped cell reads as degrees given up.
export function moveCost(m: Move, classMaxC: number): string[] {
  const out: string[] = [];
  if (m.coresDelta > 0) out.push(`${m.coresDelta} more cores`);
  else if (m.coresDelta < 0) out.push(`${-m.coresDelta} fewer cores`);
  else if (m.changes.includes("cpu")) out.push("same core count");
  if (m.baysDelta < 0) out.push(`${plural(-m.baysDelta, "drive bay", "drive bays")} fewer`);
  else if (m.baysDelta > 0) out.push(`${plural(m.baysDelta, "drive bay", "drive bays")} more`);
  if (m.driveTypeChanged) out.push("a different drive type");
  if (m.inletCapC < classMaxC) out.push(`room at most ${m.inletCapC} °C, not ${classMaxC}`);
  else if (m.inletCapC > classMaxC) out.push(`room up to ${m.inletCapC} °C`);
  else out.push(`room up to the full ${m.inletCapC} °C`);
  return out;
}

// The request that loads the move's order.
export function moveRequest(m: Move): { cpu: string; chassis: string; ashrae: string } {
  return { cpu: m.cpuModel, chassis: m.chassisId, ashrae: m.ashrae };
}

// One order, as the #order= hash spells it.
export function moveKey(m: Move): string {
  return `${m.cpuModel}/${m.chassisId}/${m.ashrae}`;
}
