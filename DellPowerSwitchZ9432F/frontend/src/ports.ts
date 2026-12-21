// Pure helpers for the faceplate: where each of the 32 cages sits, how a
// cage is drawn for its optic's verdict, which way the air goes, and the
// words for all of it. No React, no DOM, so `npm test` (node --test) can
// run them.
import type { Airflow, PortOptic, SwitchState } from "./types.ts";

export const PORTS = 32;
const COLUMNS = 16;

export interface Cage {
  x: number;
  y: number;
  w: number;
  h: number;
  // 1..32. The top row holds the odd ports, the bottom row the even ones.
  // The numbering is illustrative: it was not read from a Dell drawing.
  port: number;
}

// Cage rectangles inside the cage block at (x, y) of width w and height h:
// two rows of sixteen under the block's label, with a line left free at the
// bottom for the sum.
export function cages(x: number, y: number, w: number, h: number): Cage[] {
  const cw = 3.6;
  const pitch = (w - 2 * 1.6 - cw) / (COLUMNS - 1);
  const ch = (h - 4.4 - 3.6 - 0.8) / 2;
  const top = y + 4.4;
  const out: Cage[] = [];
  for (let row = 0; row < 2; row++)
    for (let c = 0; c < COLUMNS; c++)
      out.push({
        x: x + 1.6 + c * pitch,
        y: top + row * (ch + 0.8),
        w: cw,
        h: ch,
        port: 2 * c + 1 + row,
      });
  return out;
}

// How one cage is drawn.
//   unjudged   an optic is plugged and the switch has not checked it
//   fits       powered, at or under the all-port ceiling
//   high       powered, in one of the four 20 W ports
//   confirm    powered on reverse airflow: threshold not published
//   rejected   refused by the port check
//   dark       accepted by the check, but the switch has no power
//   empty      no optic
export type CageLook = "unjudged" | "fits" | "high" | "confirm" | "rejected" | "dark" | "empty";

export function cageLook(o: PortOptic): CageLook {
  if (o.verdict === "empty") return "empty";
  if (!o.checked) return "unjudged";
  if (o.verdict === "rejected") return "rejected";
  if (!o.powered) return "dark";
  if (o.verdict === "fits-high-power") return "high";
  if (o.verdict === "to-confirm") return "confirm";
  return "fits";
}

export const LOOK_LABEL: Record<CageLook, string> = {
  unjudged: "plugged, not yet checked",
  fits: "powered",
  high: "powered, a 20 W port",
  confirm: "powered, to confirm",
  rejected: "refused",
  dark: "no power",
  empty: "empty",
};

// The optic's watts against the most its cage may hold: 1 at the ceiling,
// over 1 when the optic asks for more than the cage allows.
export function loadRatio(o: PortOptic): number {
  return o.ceilingWatts > 0 ? o.watts / o.ceilingWatts : 0;
}

// Fill opacity for a powered cage: fuller the nearer its ceiling.
export function loadOpacity(o: PortOptic): number {
  return 0.35 + 0.6 * Math.min(loadRatio(o), 1);
}

// Which air band is the intake: the port side on normal airflow.
export function airRole(regionId: string, airflow: Airflow): "intake" | "exhaust" {
  const portSide = regionId === "io-side-air";
  return (airflow === "io-to-psu") === portSide ? "intake" : "exhaust";
}

export const AIRFLOW_NAME: Record<Airflow, string> = {
  "io-to-psu": "I/O to PSU (normal)",
  "psu-to-io": "PSU to I/O (reverse)",
};

// "ports 1 to 4", "port 5", "ports 3, 10, 17".
export function portList(ports: readonly number[]): string {
  if (ports.length === 0) return "none";
  if (ports.length === 1) return `port ${ports[0]}`;
  const run = ports.every((p, i) => i === 0 || p === ports[i - 1] + 1);
  return run ? `ports ${ports[0]} to ${ports[ports.length - 1]}` : `ports ${ports.join(", ")}`;
}

type Summary = Pick<
  SwitchState,
  "switchOn" | "opticsWatts" | "opticsAskedWatts" | "opticsOverBudget" | "opticsToConfirm" | "portOptics"
>;

// The line under the cages.
export function opticsBadge(s: Summary): string {
  const checked = s.portOptics.some((o) => o.checked);
  if (!checked) return `${s.opticsAskedWatts} W of optics plugged, not yet checked`;
  if (!s.switchOn) return "no power: every optic is off";
  const confirm = s.opticsToConfirm > 0 ? ` · ${s.opticsToConfirm} to confirm` : "";
  return `${s.opticsWatts} W of optics powered · ${s.opticsOverBudget} refused${confirm}`;
}

// One sentence for a screen reader: the sum, then what is refused.
export function describePorts(s: Summary & Pick<SwitchState, "airflow" | "rejectedOptics" | "linksUp">): string {
  const refused =
    s.rejectedOptics.length > 0 ? ` Refused: ${portList(s.rejectedOptics)}.` : "";
  return (
    `32 QSFP56-DD cages, airflow ${AIRFLOW_NAME[s.airflow]}. ${opticsBadge(s)}.` +
    `${refused} ${s.linksUp} links up.`
  );
}

// A fan or supply the current step has taken away: the switch has power and
// the trace step no longer lights the module.
export function moduleOut(
  kind: string,
  id: string,
  s: Pick<SwitchState, "switchOn" | "phase" | "activeRegions"> | null | undefined,
): boolean {
  if (!s || !s.switchOn) return false;
  if (kind === "fan") return s.phase === "fanfault" && !s.activeRegions.includes(id);
  if (kind === "supply") return s.phase === "psufault" && !s.activeRegions.includes(id);
  return false;
}
