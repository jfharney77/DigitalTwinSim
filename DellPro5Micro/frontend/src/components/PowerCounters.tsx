import type { DayPhase, PowerState } from "../types";

const PHASE_LABEL: Record<DayPhase, string> = {
  off: "unplugged",
  plug: "adapter connected, standby",
  boot: "booting",
  idle: "idle desktop",
  burst: "all-core burst",
  sustained: "sustained, 30 minutes on",
  loaded: "sustained, ports loaded",
  standby: "asleep",
};

function w(watts: number): string {
  return `${watts.toFixed(1)} W`;
}

export function PowerCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerState | null;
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
        <span>over budget</span>
        <span className="hero">{state ? w(state.overBudgetWatts) : "0.0 W"}</span>
      </div>
      <div className="stat">
        <span>internal power supplies</span>
        <span className="hero">{state ? state.internalPowerSupplies : 0}</span>
      </div>
      <div className="stat">
        <span>adapter rating</span>
        <span>{state ? w(state.adapterRatingWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>system draw</span>
        <span className="hero">{state ? w(state.systemWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>headroom</span>
        <span>{state ? w(state.headroomWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>processor package</span>
        <span>{state ? w(state.packageWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>memory</span>
        <span>{state ? w(state.memoryWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>storage</span>
        <span>{state ? w(state.storageWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>platform (fan, regulators, network)</span>
        <span>{state ? w(state.platformWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>delivered by the USB ports</span>
        <span>{state ? w(state.portsWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>performance vs first pass</span>
        <span className="hero">
          {state && state.performancePercent > 0
            ? `${state.performancePercent}%`
            : "no job running"}
        </span>
      </div>
      <div className="stat">
        <span>heat to remove from the chassis</span>
        <span>{state ? w(state.chassisHeatWatts) : "—"}</span>
      </div>
      <div className="stat">
        <span>blower</span>
        <span>{state ? `${state.fanPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>from the wall · lost in the adapter</span>
        <span>
          {state ? `${w(state.wallWatts)} · ${w(state.adapterLossWatts)}` : "—"}
        </span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          {state.packageWatts} + {state.memoryWatts} + {state.storageWatts} +{" "}
          {state.platformWatts} + {state.portsWatts} = {w(state.systemWatts)}{" "}
          of {state.adapterRatingWatts.toFixed(0)} W
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Over budget reads zero on every step. It is computed, not fixed: the
        five columns are summed and compared with the adapter&rsquo;s rating,
        and a desktop-class processor in the same sum would read over.
        Internal power supplies is counted from the map. Performance is the
        counter that is allowed to fall: 95% on the sustained run is
        StorageReview&rsquo;s measurement. The 90 W rating is sourced; the
        watts per component, the adapter efficiency and the blower duty are
        illustrative.
      </div>
    </div>
  );
}
