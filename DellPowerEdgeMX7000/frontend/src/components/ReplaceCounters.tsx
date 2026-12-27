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
  borrowed: "slot 4 sled pulled",
  moved: "sled 4 seated in bay 3",
  tested: "bay 3 tested, volume 4 unserved",
  returned: "sled pulled from bay 3",
  redeploy: "slot 4 profile redeployed",
  restored: "slot 4 served again",
  replacing: "replacement being deployed",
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
  const ids4 = state?.slotIdentities[3] ?? [];
  const swap = state?.workloadsRunning !== undefined;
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
      {swap && state && (
        <>
          <div className="stat hero-stat">
            <span>workloads running</span>
            <span className="swap-workloads">{state.workloadsRunning} / 4</span>
          </div>
          <div className="stat hero-stat">
            <span>sleds wearing another identity</span>
            <span>{state.sledsWearingAnotherIdentity}</span>
          </div>
          <div className="stat">
            <span>volumes served</span>
            <span>{state.volumesServed?.join(", ")}</span>
          </div>
          <div className="stat">
            <span>sled in hand</span>
            <span>{state.sledInHand ?? "none"}</span>
          </div>
        </>
      )}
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
      {swap && (
        <div className="stat">
          <span>slot 4 on the wire</span>
          <span>{ids4.length > 0 ? `${ids4[0]} +${ids4.length - 1}` : "links down"}</span>
        </div>
      )}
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
      {swap ? (
        <div className="mini" style={{ marginTop: 8 }}>
          Workloads running counts the boot volumes with a booted sled on them.
          Sleds wearing another identity counts sleds presenting the addresses
          of a slot they did not start in. Identities changed compares each slot
          with its own past, so a sled that moves does not register. That slot
          profiles own the identities is Dell's documented behaviour; that the
          moved sled is redeployed without anyone being asked, the service
          tags, the addresses and the timings are this twin's assumptions or
          illustrative.
        </div>
      ) : (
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
      )}
    </div>
  );
}
