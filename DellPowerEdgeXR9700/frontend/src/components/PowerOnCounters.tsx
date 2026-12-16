import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off, cold-soaked",
  standby: "standby, host held off",
  preheat: "preheating",
  boot: "booting",
  onair: "sectors on air",
  load: "working day",
  hotday: "hottest rated afternoon",
  evening: "evening",
};

function temp(c: number): string {
  return `${c.toFixed(1)} °C`;
}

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
        <span>outside air</span>
        <span>
          {state
            ? `${state.ambientC} °C${state.sunOnShell ? ", full sun" : ""}`
            : "—"}
        </span>
      </div>
      <div className="stat hero-zero">
        <span>outside air through the enclosure</span>
        <span>
          {state ? `${state.outsideAirThroughEnclosureCfm} CFM` : "0 CFM"}
        </span>
      </div>
      <div className="stat">
        <span>power dissipated inside</span>
        <span>{state ? `${state.insideWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat out through the shell</span>
        <span>{state ? `${state.shellWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heat warming the box</span>
        <span>{state ? `${state.warmingWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>heater</span>
        <span>{state ? `${state.heaterWatts} W` : "0 W"}</span>
      </div>
      {state?.sunWatts !== undefined && (
        <>
          <div className="stat">
            <span>sunlight absorbed by the shell</span>
            <span>{state.sunWatts} W</span>
          </div>
          <div className="stat">
            <span>shell</span>
            <span>{temp(state.shellC ?? 0)}</span>
          </div>
          <div className="stat">
            <span>sky</span>
            <span>{temp(state.skyC ?? 0)}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>pump</span>
        <span>{state ? `${state.pumpPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>coolant</span>
        <span>{state ? temp(state.coolantC) : "—"}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span>{state ? temp(state.siliconC) : "—"}</span>
      </div>
      <div className="stat">
        <span>margin to the limit</span>
        <span>{state ? temp(state.headroomC) : "—"}</span>
      </div>
      {state?.pumpStopSeconds && (
        <div className="stat pump-stop-stat">
          <span>if the pump stopped now, time to the limit (assumed heat capacities)</span>
          <span>
            {Math.round(state.pumpStopSeconds[0])} to{" "}
            {Math.round(state.pumpStopSeconds[1])} s
          </span>
        </div>
      )}
      <div className="stat">
        <span>5G sectors on air</span>
        <span>{state ? `${state.sectorsOnAir} / 15` : "0 / 15"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Outside air through the enclosure is zero on every step, and once
        the pump runs the heat out through the shell equals the power
        dissipated inside, exactly. The trace skips ahead between the cold
        start, the working day and the hot afternoon. The ratings (-40 to
        46 °C, IP66, up to 15 sectors) are Dell's; the watts, temperatures,
        pump behaviour and cold-start sequence are this twin's illustrative
        model. The product is announced, and shipment is not confirmed here.
      </div>
    </div>
  );
}
