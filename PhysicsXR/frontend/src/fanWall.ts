// Pure helpers for the network airflow model (DCI-298): what state each fan
// is in at a moment of the run, worked from the event list the way the
// engine works it, what can be done to it next, and the read-out's wording.
// No number is recomputed here; the flows come from the engine's states.

import type { FanBackflow, SimEvent } from "./types";

export type FanState = "live" | "stopped" | "flap" | "empty" | "blank";

export interface FanAction {
  action: "kill-fan" | "pull-fan" | "fit-blank" | "restore-fan";
  label: string;
}

/** Each fan's state at time t. A fan can only be pulled or blanked once it
 *  is dead, and a new fan makes it live again, as in the engine. */
export function fanStates(
  events: SimEvent[], t: number, fanCount: number, backflow: FanBackflow = "stopped",
): FanState[] {
  const states: FanState[] = Array.from({ length: fanCount }, () => "live");
  const ordered = events
    .map((e, i) => ({ e, i }))
    .filter(({ e }) => e.atS <= t && e.index != null && e.index >= 0 && e.index < fanCount)
    .sort((a, b) => a.e.atS - b.e.atS || a.i - b.i);
  for (const { e } of ordered) {
    const i = e.index as number;
    if (e.action === "kill-fan" && states[i] === "live") states[i] = backflow;
    else if (e.action === "restore-fan") states[i] = "live";
    else if (e.action === "pull-fan" && states[i] !== "live") states[i] = "empty";
    else if (e.action === "fit-blank" && states[i] !== "live") states[i] = "blank";
  }
  return states;
}

const STATE_LABEL: Record<FanState, string> = {
  live: "turning",
  stopped: "stopped, still in its slot",
  flap: "stopped, flap closed",
  empty: "pulled, slot open",
  blank: "blank fitted",
};

export function stateLabel(state: FanState): string {
  return STATE_LABEL[state];
}

/** What a technician can do to a fan in this state. */
export function fanActions(state: FanState, index: number): FanAction[] {
  const n = index + 1;
  if (state === "live") return [{ action: "kill-fan", label: `Stop fan ${n}` }];
  const out: FanAction[] = [];
  if (state !== "empty" && state !== "blank") out.push({ action: "pull-fan", label: `Pull fan ${n}` });
  if (state !== "blank") out.push({ action: "fit-blank", label: `Fit a blank over ${n}` });
  out.push({ action: "restore-fan", label: `Fit a new fan ${n}` });
  return out;
}

const ZONE_LABEL: Record<string, string> = {
  "lane-a": "processor lane",
  "lane-b": "card lane",
  "socket-1": "CPU 1 side",
  "socket-2": "CPU 2 side",
};

export function zoneLabel(id: string): string {
  return ZONE_LABEL[id] ?? id;
}

/** "processor lane 16.9 CFM · card lane 25.0 CFM"; a duct running backwards
 *  says so instead of showing a minus sign. */
export function zoneLine(zoneCfm: Record<string, number>): string {
  return Object.entries(zoneCfm)
    .map(([id, q]) =>
      q < 0
        ? `${zoneLabel(id)} ${Math.abs(q).toFixed(1)} CFM backwards`
        : `${zoneLabel(id)} ${q.toFixed(1)} CFM`)
    .join(" · ");
}

/** "processor lane 100% · card lane 62%" for zone-first control. */
export function speedLine(zoneRpmPct: Record<string, number>): string {
  return Object.entries(zoneRpmPct)
    .map(([id, r]) => `${zoneLabel(id)} ${r.toFixed(0)}%`)
    .join(" · ");
}

/** One sentence under the read-out, or null when the wall is healthy. */
export function wallAdvice(states: FanState[], shortfallPct: number): string | null {
  if (states.includes("empty")) {
    return "An open slot is the widest way back for the air. Leave a dead fan in, or fit a blank.";
  }
  if (states.some((s) => s === "stopped" || s === "flap")) {
    return `The duct behind the dead fan has ${shortfallPct.toFixed(0)}% less air than a healthy wall would give it at this speed.`;
  }
  if (states.includes("blank")) {
    return "With a blank fitted nothing runs backwards; the duct has one fan doing the work of two.";
  }
  return null;
}
