import type { ReplacePhase, ReplaceState, SlotState } from "../types";

const PHASE_LABEL: Record<ReplacePhase, string> = {
  attached: "four running, profiles attached",
  fault: "slot 3 sled down",
  pulled: "slot 3 empty, profile kept",
  inserted: "replacement seated",
  inventory: "new sled inventoried",
  deploy: "profile being deployed",
  fabric: "logging in with the slot's addresses",
  boot: "booting the same volume",
  steady: "four running again",
};

const SLOT_LABEL: Record<SlotState, string> = {
  running: "running",
  failed: "FAULT",
  empty: "empty",
  standby: "standby, host off",
  deploying: "profile deploying",
  post: "self-test, logged in",
  booting: "booting",
};

export function ReplaceCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: ReplaceState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const ids = state?.slotIdentities[2] ?? [];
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
      <div className="stat hero-stat">
        <span>identities changed</span>
        <span>{state ? state.identitiesChanged : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>settings re-entered</span>
        <span>{state ? state.settingsReEntered : 0}</span>
      </div>
      <div className="stat hero-stat">
        <span>neighbours disturbed</span>
        <span>{state ? state.neighboursDisturbed : 0}</span>
      </div>
      {[0, 1, 2, 3].map((i) => (
        <div className="stat" key={i}>
          <span>slot {i + 1}</span>
          <span>
            {state
              ? `${SLOT_LABEL[state.slotStates[i]]} · ${state.sledTags[i] ?? "no sled"}`
              : "—"}
          </span>
        </div>
      ))}
      <div className="stat">
        <span>slot 3 on the wire</span>
        <span>{ids.length > 0 ? `${ids[0]} +${ids.length - 1}` : "links down"}</span>
      </div>
      <div className="stat">
        <span>profiles attached</span>
        <span>{state ? `${state.profilesAttached} / 4` : "—"}</span>
      </div>
      <div className="stat">
        <span>pool identities reserved</span>
        <span>{state ? state.identitiesReserved : "—"}</span>
      </div>
      <div className="stat">
        <span>slots logged in to the fabrics</span>
        <span>{state ? `${state.fabricLogins} / 4` : "—"}</span>
      </div>
      <div className="stat">
        <span>hands-on actions</span>
        <span>{state ? state.handsOnActions : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The three counters at the top exist to be zero, and each is counted.
        Identities changed compares the addresses every slot presents with
        the ones it presented at the start. Settings re-entered walks the
        list of what a replacement needs and counts what nothing supplies.
        Neighbours disturbed compares the other slots across every step.
        The service tag beside slot 3 changes; the address on the wire does
        not. That slot profiles own the identities and deploy on insert is
        Dell's documented behaviour. Service tags, addresses and timings are
        illustrative, and the build boots from a SAN volume so that no drive
        has to move.
      </div>
    </div>
  );
}
