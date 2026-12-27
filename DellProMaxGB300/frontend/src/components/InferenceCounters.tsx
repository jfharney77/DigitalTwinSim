import type { InferencePhase, InferenceState } from "../types";

const PHASE_LABEL: Record<InferencePhase, string> = {
  off: "off — beside the desk",
  power: "supply and pump on",
  post: "memories and link trained",
  boot: "OS booting from NVMe",
  map: "model mapped into one space",
  prefill: "prefill — reading the prompt",
  decode: "decode — tokens streaming",
  sustained: "sustained — an hour later",
};

function fmtWatts(w: number): string {
  return w >= 1000 ? `${Math.round(w / 10) / 100} kW` : `${w} W`;
}

export function InferenceCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: InferenceState | null;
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
        <span>explicit copies</span>
        <span>
          {state ? `${state.explicitCopiesGb} GB` : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>memory the GPU can address</span>
        <span>{state ? `${state.coherentMemoryGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>weights in HBM3e</span>
        <span>{state ? `${state.weightsHbmGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>weights in LPDDR5X</span>
        <span>{state ? `${state.weightsLpddrGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>read from NVMe</span>
        <span>{state ? `${state.storageReadGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>GPU loads over C2C</span>
        <span>{state ? `${state.c2cGbps} GB/s` : "0 GB/s"}</span>
      </div>
      <div className="stat">
        <span>tokens per second</span>
        <span>{state ? state.tokensPerSecond : 0}</span>
      </div>
      <div className="stat">
        <span>power from the supply</span>
        <span>{state ? fmtWatts(state.powerWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>drawn from the wall</span>
        <span>{state ? fmtWatts(state.wallWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Explicit copies is the number this machine exists to keep at zero:
        the model sits across both memories and the GPU reads the LPDDR5X
        share in place. GPU loads over C2C show that data still moves, as
        reads, at LPDDR5X speed, which is why placement sets the token rate.
        Capacities and bandwidths are published figures; the model size,
        placement, rates, watts and timings are illustrative.
      </div>
    </div>
  );
}
