import type { PowerOnPhase, PowerOnState, SledPhase } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off, no AC",
  standby: "standby: plant and four iDRACs",
  first: "one sled starting",
  staggered: "four boots, four clocks",
  running: "four servers running",
  fault: "sled 3 down",
  service: "sled 3 pulled",
  rejoin: "replacement booting alone",
  steady: "four servers again",
  "supply-fault": "one supply down",
  "supply-restored": "supply replaced, sleds running",
  "board-fault": "power board down: all four dark",
  "board-service": "powered off, board out",
  "board-restored": "new board in, still off",
};

const SLED_LABEL: Record<SledPhase, string> = {
  off: "off",
  standby: "standby",
  post: "self-test",
  os: "running",
  failed: "FAULT",
  removed: "removed",
};

export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const down = state?.serversDownForOneRepair;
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
      {down !== undefined && (
        <div className="stat hero-stat repair-stat">
          <span>servers down for one repair</span>
          <span>{down}</span>
        </div>
      )}
      <div className="stat hero-stat">
        <span>shared beyond power and cooling</span>
        <span>{state ? state.sharedBeyondPlant : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>neighbours disturbed</span>
        <span>{state ? state.neighboursDisturbed : 0}</span>
      </div>
      {[0, 1, 2, 3].map((i) => (
        <div className="stat" key={i}>
          <span>sled {i + 1}</span>
          <span>
            {state
              ? `${SLED_LABEL[state.sledPhases[i]]} · ${state.sledWatts[i]} W`
              : "off · 0 W"}
          </span>
        </div>
      ))}
      <div className="stat">
        <span>fans, power supplies, losses</span>
        <span>{state ? `${state.plantWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>wall power (sleds + plant)</span>
        <span>{state ? `${state.powerWatts.toLocaleString("en-US")} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>shared fan speed</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>power supplies online</span>
        <span>{state ? `${state.psusOnline} / 2` : "0 / 2"}</span>
      </div>
      <div className="stat">
        <span>iDRACs answering</span>
        <span>{state ? `${state.bmcsUp} / 4` : "0 / 4"}</span>
      </div>
      <div className="stat">
        <span>{down === undefined ? "elapsed (illustrative)" : "clock"}</span>
        <span>
          {down !== undefined ? "order only" : state ? `t+${state.elapsedSeconds}s` : "t+0s"}
        </span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The two counters at the top exist to be zero. The first is counted
        from the map: parts serving more than one sled that are not power,
        cooling or their boards. The second is counted from the trace: sleds
        whose draw moved because a neighbour changed state. Wall power is the
        four sleds plus the plant, exactly. The fans follow the hottest sled,
        which is the one way a sled is felt by its neighbours; that rule is
        this twin's reading, since Dell does not publish it. Watts, fan
        speeds and timings are illustrative, meant to show shape and order
        of magnitude, not a measurement of your enclosure.
      </div>
    </div>
  );
}
