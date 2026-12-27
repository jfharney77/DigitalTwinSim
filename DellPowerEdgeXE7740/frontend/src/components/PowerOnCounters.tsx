import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  empty: "racked, cage empty",
  populate: "eight double-wide cards fitted",
  poweron: "supplies energized",
  load: "full load",
  derate: "line at low voltage",
  psufail: "one GPU-zone supply failed",
  swap: "sixteen single-wide cards fitted",
  reload: "full load again",
  rederate: "line at low voltage again",
  refail: "the same supply failed again",
};

function watts(w: number): string {
  return `${w.toLocaleString("en-US")} W`;
}

function signed(w: number): string {
  return w < 0 ? `−${watts(-w)}` : watts(w);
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
      <h2>Power budget</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      {state && (
        <>
          <div className="stat">
            <span>cards fitted</span>
            <span>
              {state.cards} × up to {watts(state.cardCapWatts)}
            </span>
          </div>
          <div className="stat">
            <span>accelerator budget</span>
            <span>{watts(state.accelWatts)}</span>
          </div>
          <div className="stat">
            <span>GPU zone budget</span>
            <span>{watts(state.gpuZoneLoadWatts)}</span>
          </div>
          <div className="stat">
            <span>line voltage</span>
            <span>{state.lineVolts} V</span>
          </div>
          <div className="stat">
            <span>rating of one supply</span>
            <span>{watts(state.psuWatts)}</span>
          </div>
          <div className="stat">
            <span>supplies live</span>
            <span>
              {state.psusLive} / 8 ({state.gpuZonePsusLive} in the GPU zone)
            </span>
          </div>
          <div className="stat">
            <span>lost to the line voltage</span>
            <span>{watts(state.capacityLostToLineWatts)}</span>
          </div>
          <div className="stat">
            <span>GPU zone, either grid lost</span>
            <span>{watts(state.gpuZoneGuaranteedWatts)}</span>
          </div>
          <div className="stat">
            <span>headroom</span>
            <span className={state.gridRedundant ? "" : "headroom-short"}>
              {signed(state.gpuZoneHeadroomWatts)}
              {state.gridRedundant ? "" : " (short)"}
            </span>
          </div>
          <div className="stat">
            <span>Dell's inlet-air limit</span>
            <span>{state.maxInletC} °C</span>
          </div>
          <div className="stat">
            <span>processors (TDP)</span>
            <span>{watts(state.cpuWatts)}</span>
          </div>
        </>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Card limits, supply ratings, the fan, baseboard and network-card
        figures, the inlet limits and the processor TDP are Dell's. The
        budgets, the headroom and the grid each supply sits on are this
        twin's arithmetic and placement: Dell publishes which configurations
        it supports, not the formula iDRAC uses. The two line voltages,
        230 V and 208 V, are illustrative values inside Dell's two rating
        ranges. Nothing here is a measurement.
      </div>
    </div>
  );
}
