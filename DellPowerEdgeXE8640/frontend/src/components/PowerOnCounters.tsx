import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off, racked and cabled",
  power: "PSUs energizing",
  cooling: "fans and pumps starting",
  post: "host POST",
  gpu: "GPUs enumerating",
  load: "GPUs loading",
  steady: "full load",
  fault: "one pump failed",
  shutdown: "shut down",
};

const fmtWatts = (w: number) => `${w.toLocaleString("en-US")} W`;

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
        <span>server power</span>
        <span>{state ? fmtWatts(state.itWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>GPUs</span>
        <span>{state ? fmtWatts(state.gpuWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>via liquid loops</span>
        <span>{state ? fmtWatts(state.liquidLoopWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>air the room removes</span>
        <span>{state ? fmtWatts(state.airWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>facility water</span>
        <span>{state ? fmtWatts(state.facilityWaterWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>supply headroom (3+1)</span>
        <span>{state ? fmtWatts(state.psuHeadroomWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>loop pumps running</span>
        <span>{state ? `${state.pumpsRunning} of 4 (assumed)` : "—"}</span>
      </div>
      <div className="stat">
        <span>air volume needed (estimate)</span>
        <span>{state ? `${state.airflowCfm} CFM at ${state.altitudeM} m` : "—"}</span>
      </div>
      <div className="stat">
        <span>rise at sea-level airflow</span>
        <span>{state ? `${state.airRiseAtSeaLevelFlowK.toFixed(1)} K` : "—"}</span>
      </div>
      <div className="stat">
        <span>inlet limit</span>
        <span>{state ? `${state.inletLimitC} °C at ${state.altitudeM} m` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "—"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Air watts equal server watts on every step, and facility water stays
        at zero. The GPU, processor and supply figures are Dell's; the other
        watts, the airflow and the pump count are estimates. Higher sites have
        thinner air, so the same heat needs a larger volume of it.
      </div>
    </div>
  );
}
