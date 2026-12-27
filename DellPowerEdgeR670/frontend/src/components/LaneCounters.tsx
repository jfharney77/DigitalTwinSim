import type { LanePhase, LaneState } from "../types";

const PHASE_LABEL: Record<LanePhase, string> = {
  "pick-chassis": "choosing the front",
  "pick-riser": "choosing the riser",
  "pick-cpus": "fitting the processors",
  "map-lanes": "the lane map",
  verdict: "does it fit",
  "run-read": "a remote read",
  "add-second-nic": "a second network card",
  "stripe-both": "two cards, data striped",
  done: "summary",
};

// Every number here is a field of the trace step (backend/app/engine.py).
export function LaneCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: LaneState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const running = state !== null && state.servedGbps > 0;
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>stage</span>
        <span>{state ? PHASE_LABEL[state.phase] : "none"}</span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "0 / 0"}</span>
      </div>
      <div className="stat">
        <span>riser</span>
        <span>{state?.riser ?? ""}</span>
      </div>
      <div className="stat">
        <span>lanes asked for</span>
        <span className="lane-demand">{state?.lanesDemand ?? 0}</span>
      </div>
      <div className="stat">
        <span>lanes supplied</span>
        <span>{state && state.socketsFitted > 0 ? `${state.lanesSupply} (${state.socketsFitted} × 88)` : "no processors yet"}</span>
      </div>
      {state?.loads.map((l) => (
        <div className="stat" key={l.socket}>
          <span>processor {l.socket}</span>
          <span className="lane-socket">
            {l.demand} of {l.supply} ({l.demandKnown} on published wiring)
          </span>
        </div>
      ))}
      <div className="stat">
        <span>buildable</span>
        <span className="lane-flag">{state ? (state.socketsFitted === 0 ? "not yet" : state.buildable ? "yes" : "no") : ""}</span>
      </div>
      <div className="stat">
        <span>data placement</span>
        <span>{running ? state.placement : "not running"}</span>
      </div>
      <div className="stat">
        <span>drive-side ceiling</span>
        <span>{running ? `${state.driveCeilingGbps.toFixed(1)} GB/s` : "not running"}</span>
      </div>
      <div className="stat">
        <span>network ceiling</span>
        <span>{running ? `${state.networkCeilingGbps.toFixed(0)} GB/s (${state.nics} card${state.nics === 1 ? "" : "s"})` : "not running"}</span>
      </div>
      <div className="stat">
        <span>served, at most</span>
        <span className="lane-served">{running ? `${state.servedGbps.toFixed(0)} GB/s` : "0"}</span>
      </div>
      <div className="stat">
        <span>crosses UPI</span>
        <span className="lane-cross">
          {running ? `${state.crossSocketGbps.toFixed(0)} GB/s (${state.crossSocketPercent.toFixed(0)}%)` : "0"}
        </span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Slot widths, drive counts and 88 lanes per processor are Dell&apos;s
        and Intel&apos;s. Which processor each slot rides is a third
        party&apos;s copy of Dell&apos;s riser table. Lanes per drive (x4),
        which processor each drive rides (half on each) and the network
        card&apos;s 50 GB/s are this twin&apos;s assumptions. GB/s figures
        are ceilings from arithmetic, not measurements.
      </div>
    </div>
  );
}
