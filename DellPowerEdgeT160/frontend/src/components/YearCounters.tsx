import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import { duration } from "./PowerCut";
import type { ArrayState, OfficeState, ServerState, YearPhase } from "../types";

const PHASE_LABEL: Record<YearPhase, string> = {
  delivered: "delivered, unplugged",
  standby: "standby power only",
  poweron: "main rails up",
  post: "self-test",
  idle: "idle",
  workday: "office hours",
  closet: "closet, summer afternoon",
  psufail: "power supply failed",
  waiting: "waiting for the part",
  repaired: "supply replaced",
  drivefail: "one drive failed",
  driveswap: "planned drive swap",
  rebuild: "mirror rebuilding",
  yearend: "year end",
  working: "office hours",
  cut: "mains failed",
  onbattery: "on the UPS battery",
  cleanshutdown: "clean shutdown",
  dead: "no power",
  powerreturns: "mains back",
  recovered: "recovered",
};

const SERVER_LABEL: Record<ServerState, string> = {
  off: "off",
  standby: "standby",
  running: "running",
  down: "down",
};

const ARRAY_LABEL: Record<ArrayState, string> = {
  none: "no RAID",
  optimal: "mirror optimal",
  degraded: "mirror degraded",
  rebuilding: "mirror rebuilding",
  failed: "drive failed",
  unknown: "mirror state unknown",
};

export function hours(h: number): string {
  return `${Number(h.toFixed(1))} h`;
}

export function YearCounters({
  state,
  stepIndex,
  stepCount,
  viz,
  trace,
  cut = false,
}: {
  state: OfficeState | null;
  stepIndex: number;
  stepCount: number;
  viz: Viz | null;
  trace: readonly OfficeState[];
  // The power-cut scenario counts downtime in minutes where it is short.
  cut?: boolean;
}) {
  const down = cut ? duration : hours;
  const efficiency = !state
    ? "—"
    : state.dcWatts === 0
      ? "no load"
      : `${state.efficiencyPercent.toFixed(1)}% at ${state.loadPercent.toFixed(1)}% load${
          state.efficiencyPublished ? "" : ", not published"
        }`;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={stepIndex} />
      <p className="mini outside-chassis">
        Not counted above, outside the chassis: the socket.
      </p>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>server</span>
        <span>{state ? SERVER_LABEL[state.serverState] : "—"}</span>
      </div>
      <div className="stat">
        <span>parts with no spare</span>
        <span>{state ? state.exposed.join(", ") : "—"}</span>
      </div>
      <div className="stat">
        <span>downtime so far</span>
        <span>{state ? down(state.downtimeHours) : "—"}</span>
      </div>
      <div className="stat">
        <span>unplanned · planned</span>
        <span>
          {state
            ? `${down(state.unplannedDowntimeHours)} · ${down(state.plannedDowntimeHours)}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>wall power</span>
        <span>{state ? `${state.wallWatts} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>DC load + conversion loss</span>
        <span>
          {state ? `${state.dcWatts} W + ${state.conversionLossWatts} W` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>supply efficiency</span>
        <span>{efficiency}</span>
      </div>
      <div className="stat">
        <span>this draw for a year</span>
        <span>{state ? `${state.kwhPerYear} kWh` : "—"}</span>
      </div>
      <div className="stat">
        <span>air in · class limit</span>
        <span>
          {state ? `${state.roomTempC} °C · ${state.ambientLimitC} °C` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>ambient headroom</span>
        <span>
          {state
            ? `${state.ambientHeadroomC} °C${state.inSpec ? "" : ", out of specification"}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>drives</span>
        <span>
          {state ? `${state.drivesHealthy} healthy, ${ARRAY_LABEL[state.arrayState]}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>day (illustrative)</span>
        <span>{state ? state.elapsedDays : "—"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The first counter is the number of parts whose single failure stops
        the server. It is computed on every step from the build and the
        health of its drives, and Dell lists no option that takes the supply
        or the processor off it. Efficiency targets and ambient limits are
        Dell&apos;s; watts, hours, days and the closet temperature are
        illustrative. &quot;Not published&quot; marks a load below 20% of the
        supply&apos;s rating, where Dell&apos;s table has no figure and the
        20% figure is held, which is a best case.
      </div>
    </div>
  );
}
