import type { PairPhase, PairState } from "../types";

const PHASE_LABEL: Record<PairPhase, string> = {
  off: "off — one box on the desk",
  power: "first unit powered",
  boot: "DGX OS booted",
  fits: "loading a model that fits",
  single: "one box generating",
  refused: "larger model refused",
  cable: "second unit cabled",
  linktrain: "link up",
  split: "model split across both",
  prefill: "prefill across the pair",
  decode: "decode across the pair",
  steady: "steady — an hour later",
  peerlost: "second unit lost",
  failed: "request failed",
  rejoin: "second unit booted again",
  retrain: "link up again",
  reload: "loading both halves again",
  recovered: "steady again",
  fallback: "smaller model on one unit",
};

// The cable ranges from megabits (per-token activations) to tens of
// gigabits (the model's second half), so pick the unit that reads.
function fmtCable(gbps: number): string {
  if (gbps === 0) return "0";
  return gbps < 1 ? `${Math.round(gbps * 10000) / 10} Mb/s` : `${gbps} Gb/s`;
}

export function PairCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PairState | null;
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
        <span>switches between the units</span>
        <span>{state ? state.switchesBetweenUnits : 0}</span>
      </div>
      <div className="stat">
        <span>memory a model can use</span>
        <span>{state ? `${state.memoryPoolGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>address spaces</span>
        <span>{state ? state.addressSpaces : 0}</span>
      </div>
      <div className="stat">
        <span>units powered</span>
        <span>{state ? state.unitsPowered : 0}</span>
      </div>
      <div className="stat">
        <span>link</span>
        <span>{state?.linkUp ? "up, 200 Gb/s" : "down"}</span>
      </div>
      <div className="stat">
        <span>model requested</span>
        <span>
          {state && state.requestedModelGb > 0
            ? `${state.requestedModelGb} GB${state.loadRefused ? " — refused" : ""}`
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>weights in first unit</span>
        <span>{state ? `${state.weightsFirstGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>weights in second unit</span>
        <span>{state ? `${state.weightsSecondGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>weights carried by the cable</span>
        <span>{state ? `${state.cableTransferredGb} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>cable, per token</span>
        <span>{state ? `${state.cableKbPerToken} kB` : "0 kB"}</span>
      </div>
      <div className="stat">
        <span>cable, wire rate</span>
        <span>{state ? fmtCable(state.cableGbps) : "0"}</span>
      </div>
      <div className="stat">
        <span>tokens per second</span>
        <span>{state ? state.tokensPerSecond : 0}</span>
      </div>
      {state?.tokensLost !== undefined && (
        <>
          <div className="stat">
            <span>seconds with no answer</span>
            <span>{state.outageSeconds} s</span>
          </div>
          <div className="stat">
            <span>tokens not produced</span>
            <span>{state.tokensLost.toLocaleString("en-US")}</span>
          </div>
          <div className="stat">
            <span>units able to serve</span>
            <span>{state.unitsAbleToServe}</span>
          </div>
          <div className="stat">
            <span>model held but unusable</span>
            <span>{state.partialModelGb} GB</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>power, both units</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Switches between the units is the number that stays at zero: one
        cable is the whole network. Memory a model can use goes from 128 GB
        to 256 GB when the link comes up, while address spaces goes to 2 and
        stays there, because the two pools are pooled by software and not
        merged. Memory size, memory bandwidth and the port rate are
        published figures; the two models, token rates, watts and timings
        are illustrative.
      </div>
    </div>
  );
}
