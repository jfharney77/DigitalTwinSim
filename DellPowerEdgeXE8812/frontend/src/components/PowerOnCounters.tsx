import { fmtRange } from "../roomRange.ts";
import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off — dry and dark",
  fill: "loop filling",
  verify: "verifying every branch",
  power: "busbar energizing",
  boot: "Vera CPUs booting",
  gpuinit: "Rubin GPUs waking",
  fuse: "NVL4 domains fusing",
  fabric: "SuperNICs training",
  load: "ramping to full load",
  steady: "steady full load",
  leak: "leak sensor tripped",
  boardoff: "one board powered off",
  service: "tray out for service",
  reverify: "re-checking one branch",
  rejoin: "board rejoined",
};

function fmtWatts(w: number): string {
  return w >= 10_000 ? `${Math.round(w / 100) / 10} kW` : `${w} W`;
}

const ROOM_TITLE =
  "An estimate for the whole rack, not a Dell figure. Low end: the power " +
  "shelves' conversion loss goes into the coolant, and the rack's skin is " +
  "loosely coupled to it (5 W/m²K, an estimate). High end: the shelves are " +
  "air-cooled, and the skin is as warm as the coolant. Both ends include the " +
  "busbar's loss. Estimates behind it: shelves 97.5% efficient at full load " +
  "and 94% at a tenth, a 50 V busbar of 20 micro-ohms, a painted rack " +
  "0.6 by 1.2 by 2.2 m in a row, coolant supplied at 40 °C, still room air " +
  "at 25 °C. Dell has published none of these for this rack.";

export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>IT load</span>
        <span>{state ? fmtWatts(state.itWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat into liquid</span>
        <span>{state ? fmtWatts(state.liquidWatts) : "0 W"}</span>
      </div>
      <div className="stat hero-zero">
        <span>heat into air</span>
        <span>{state ? fmtWatts(state.airWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>fans in the trays</span>
        <span>{state ? state.fansInstalled : 0}</span>
      </div>
      {state?.roomWattsLow !== undefined && state.roomWattsHigh !== undefined && (
        <div className="stat" data-room-range title={ROOM_TITLE}>
          <span>to the room (estimate)</span>
          <span style={{ whiteSpace: "nowrap" }}>{fmtRange(state.roomWattsLow, state.roomWattsHigh)}</span>
        </div>
      )}
      <div className="stat">
        <span>coolant flow</span>
        <span>{state ? `${state.flowLpm} L/min` : "0 L/min"}</span>
      </div>
      <div className="stat">
        <span>coolant rise</span>
        <span>{state ? `${state.coolantRiseC.toFixed(1)} °C` : "0.0 °C"}</span>
      </div>
      <div className="stat">
        <span>GPUs per NVLink domain</span>
        <span>{state ? `${state.gpusInDomain} / 4` : "0 / 4"}</span>
      </div>
      <div className="stat">
        <span>NVL4 domains fused</span>
        <span>{state ? `${state.domainsFused} / 36` : "0 / 36"}</span>
      </div>
      {state?.gpusAvailable !== undefined && (
        <div className="stat">
          <span>GPUs in service</span>
          <span>{state.gpusAvailable} / 144</span>
        </div>
      )}
      <div className="stat">
        <span>scale-out fabric</span>
        <span>{state?.fabricUp ? "up" : "down"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Heat into liquid equals IT load on every step, exactly, and heat into
        air is zero on every step: there are no fans to move any. Coolant is
        flowing before the first watt. Load, flow, and temperature rise are
        illustrative, sized to Dell's figure of more than 300 kW per rack;
        this platform is announced, not shipping.
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        IT load, heat into liquid and heat into air are drawn around the
        trays. "To the room" is drawn around the whole rack: the power shelves' conversion loss, the busbar,
        and the rack's warm outer surfaces. It is an estimate, and its range
        is set by how the shelves are cooled, which Dell has not published.
        If they are air-cooled they have fans of their own, so zero fans
        describes the trays.
      </div>
    </div>
  );
}
