import type { PopulatePhase, PopulateState } from "../types";

const PHASE_LABEL: Record<PopulatePhase, string> = {
  off: "empty board",
  populate: "filling the channels",
  train: "trained at 6,400 MT/s",
  stream: "triad on one core",
  scale: "adding cores",
  "mrdimm-ghost": "counterfactual, not on Dell's spec sheet",
};

// Every number here is a field of the trace step; nothing is computed in the
// frontend (backend/app/memory.py).
export function PopulateCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PopulateState | null;
  stepIndex: number;
  stepCount: number;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>channels populated</span>
        <span>{state ? `${state.channelsPopulated} of 24` : "0"}</span>
      </div>
      <div className="stat">
        <span>DIMMs a channel</span>
        <span className="pop-dpc">{state ? state.dimmsPerChannel : 0}</span>
      </div>
      <div className="stat">
        <span>capacity</span>
        <span className="pop-capacity">{(state?.capacityGb ?? 0).toLocaleString("en-US")} GB</span>
      </div>
      <div className="stat">
        <span>ceiling a socket</span>
        <span className="pop-bandwidth">{state ? `${state.peakGbpsPerSocket.toFixed(1)} GB/s` : "0.0 GB/s"}</span>
      </div>
      <div className="stat bw-hero">
        <span>ceiling a core, vs the R770</span>
        <span className="pop-per-core">
          {state ? `${state.gbpsPerCore.toFixed(2)} vs ${state.r770GbpsPerCore.toFixed(2)} GB/s` : "0.00"}
        </span>
      </div>
      <div className="stat">
        <span>cores on the triad</span>
        <span>{state?.coresActive ?? 0}</span>
      </div>
      <div className="stat">
        <span>delivered (estimate-based)</span>
        <span className="pop-delivered">{state ? `${state.deliveredGbps.toFixed(2)} GB/s` : "0.00 GB/s"}</span>
      </div>
      <div className="stat">
        <span>knee (estimate)</span>
        <span>{state && state.kneeCores > 0 ? `about ${Math.round(state.kneeCores)} cores` : "none"}</span>
      </div>
      <div className="stat">
        <span>processor watts (illustrative)</span>
        <span>{state ? `${state.processorWatts.toFixed(1)} W` : "0.0 W"}</span>
      </div>
      {state?.counterfactual && (
        <div className="stat bw-ghost">
          <span>MRDIMM 8,800 (not on Dell&apos;s spec sheet)</span>
          <span className="pop-ghost">
            {state.mrdimmPeakGbpsPerSocket.toFixed(1)} GB/s a socket · {state.mrdimmGbpsPerCore.toFixed(2)} a core
          </span>
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Slots, speed, capacity and cores are from Dell&apos;s R770AP page and
        Intel&apos;s 6980P page. Ceilings are arithmetic. Delivered bandwidth
        and the knee rest on two labelled estimates (one core&apos;s pull and
        the sustained share of peak). Intel lists MRDIMM 8,800 for the 6980P;
        Dell&apos;s R770AP page lists RDIMM only.
      </div>
    </div>
  );
}
