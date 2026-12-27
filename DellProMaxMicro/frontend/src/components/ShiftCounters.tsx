import type { LimitedBy, ShiftPhase, ShiftState } from "../types";

const PHASE_LABEL: Record<ShiftPhase, string> = {
  idle: "idle",
  viewport: "viewport work",
  burst: "burst: processor at PL2",
  sustained: "sustained render",
  done: "render done",
};

const BY: Record<LimitedBy, string> = {
  demand: "gets what it asks",
  heat: "capped by heat",
  adapter: "gives back to the adapter",
};

const w = (x: number) => `${x.toFixed(1)} W`;

export function ShiftCounters({
  state,
  stepIndex,
  stepCount,
  ratingW,
}: {
  state: ShiftState | null;
  stepIndex: number;
  stepCount: number;
  ratingW: number;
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
        <span>over budget</span>
        <span className="hero">{state ? w(state.overBudgetWatts) : "0.0 W"}</span>
      </div>
      <div className="stat">
        <span>processor given back</span>
        <span className="hero">{state ? w(state.cpuGivenBackWatts) : "0.0 W"}</span>
      </div>
      <div className="stat">
        <span>power supplies inside</span>
        <span>{state ? state.internalPowerSupplies : 0}</span>
      </div>
      <div className="stat">
        <span>adapter</span>
        <span>{state ? `${w(state.systemWatts)} of ${ratingW} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>processor</span>
        <span>
          {state ? `${w(state.cpuWatts)} of ${w(state.cpuDemandWatts)}, ${BY[state.cpuLimitedBy]}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>card</span>
        <span>
          {state ? `${w(state.gpuWatts)} of ${w(state.gpuDemandWatts)}, ${BY[state.gpuLimitedBy]}` : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {w(state.cpuWatts)} processor + {w(state.gpuWatts)} card + {w(state.memoryWatts)} memory +{" "}
          {w(state.storageWatts)} storage + {w(state.platformWatts)} platform + {w(state.portsWatts)} ports
          = {w(state.systemWatts)}
        </div>
      )}
      <div className="stat">
        <span>temperatures</span>
        <span>
          {state
            ? `processor ${state.cpuC.toFixed(1)} °C (inlet ${state.cpuInletC.toFixed(1)}) · card ${state.gpuC.toFixed(1)} °C`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>processor energy given back</span>
        <span>{state ? `${state.cpuGivenBackWhTotal.toFixed(3)} Wh` : "—"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Adapter ratings, the card's 70 W and the chassis size are Dell's; the
        processor's 65 W, 121 W and 105 °C are Intel's. Memory, storage,
        platform and port watts, the PL2 window, the cooling and the mixing
        coefficient are estimates. The sharing rule is the twin's assumption:
        Dell does not publish how this chassis shares power.
      </div>
    </div>
  );
}
