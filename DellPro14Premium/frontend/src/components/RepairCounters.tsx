import type { Channel, HostState, RepairPhase, RepairState } from "../types";

const PHASE_LABEL: Record<RepairPhase, string> = {
  working: "working — managed in-band",
  failure: "boot failure",
  off: "powered off, on AC",
  connect: "IT connects out-of-band",
  poweron: "remote power-on",
  consent: "user consent",
  unlock: "recovery key prompt",
  repair: "repair over KVM",
  reboot: "remote restart",
  handback: "handed back",
};

// What the same phases amount to on a build with no vPro label.
const BOXED_PHASE_LABEL: Partial<Record<RepairPhase, string>> = {
  connect: "nothing to connect to",
  poweron: "boxed",
  consent: "in transit",
  repair: "waiting for a bench",
  reboot: "restarted at the bench",
  handback: "back from the round trip",
};

const HOST_LABEL: Record<HostState, string> = {
  running: "Windows running",
  "boot-failed": "boot loop",
  off: "off (management engine awake)",
  recovery: "recovery environment",
  booting: "Windows booting",
};

const CHANNEL_LABEL: Record<Channel, string> = {
  none: "none in use",
  "in-band": "in-band (agent in Windows)",
  "out-of-band": "out-of-band (management engine)",
};

function yesNo(v: boolean): string {
  return v ? "yes" : "no";
}

function fmtMinutes(m: number): string {
  const h = Math.floor(m / 60);
  const mm = Math.round(m % 60);
  return h > 0 ? `${h} h ${String(mm).padStart(2, "0")} min` : `${mm} min`;
}

export function RepairCounters({
  state,
  stepIndex,
  stepCount,
  shipRoundTripDays,
  boxed,
  keyless,
}: {
  state: RepairState | null;
  stepIndex: number;
  stepCount: number;
  shipRoundTripDays: number;
  boxed: boolean;
  keyless: boolean;
}) {
  return (
    <div className="an-panel">
      <h2>Telemetry</h2>
      <div className="stat">
        <span>phase</span>
        <span>
          {state
            ? (boxed && BOXED_PHASE_LABEL[state.phase]) || PHASE_LABEL[state.phase]
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>step</span>
        <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
      </div>
      <div className="stat">
        <span>host</span>
        <span>
          {state
            ? boxed && state.hostState === "off"
              ? "off (no vPro to wake)"
              : HOST_LABEL[state.hostState]
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>reachable in-band</span>
        <span>{state ? yesNo(state.inBandReachable) : "—"}</span>
      </div>
      <div className="stat">
        <span>reachable out-of-band</span>
        <span>{state ? yesNo(state.outOfBandReachable) : "—"}</span>
      </div>
      <div className="stat">
        <span>channel in use</span>
        <span className="cluster">{state ? CHANNEL_LABEL[state.channel] : "—"}</span>
      </div>
      <div className="stat">
        <span>OS hops on the path</span>
        <span>{state && state.activePath ? state.osHopsOnPath : "—"}</span>
      </div>
      <div className="stat">
        <span>remote screen (KVM) open</span>
        <span>{state ? yesNo(state.kvmSessionOpen) : "—"}</span>
      </div>
      {state?.driveLocked !== undefined && (
        <>
          <div className="stat">
            <span>encrypted drive</span>
            <span>{state.driveLocked ? "locked" : "unlocked"}</span>
          </div>
          <div className="stat">
            <span>recovery key</span>
            <span>
              {state.recoveryKeySource === "none"
                ? "none anywhere"
                : "in the company directory"}
            </span>
          </div>
        </>
      )}
      <div className="stat">
        <span>user actions so far</span>
        <span>{state ? state.userActions : 0}</span>
      </div>
      <div className="stat">
        <span>devices shipped</span>
        <span className="hero">{state ? state.devicesShipped : 0}</span>
      </div>
      <div className="stat">
        <span>shipped, same steps without out-of-band</span>
        <span>{state ? state.shippedWithoutOob : 0}</span>
      </div>
      <div className="stat">
        <span>elapsed</span>
        <span>{state ? fmtMinutes(state.elapsedMinutes) : "0 min"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          This stretch: {fmtMinutes(state.durationMinutes)} (illustrative).{" "}
          {boxed || (keyless && state.devicesShipped > 0)
            ? keyless
              ? `The last stretch carries a round trip of about ${shipRoundTripDays} working days (illustrative).`
              : `The last stretch carries a round trip of about ${shipRoundTripDays} working days; the earlier minutes match the remote repair's so the two line up.`
            : `The alternative is a round trip of about ${shipRoundTripDays} working days (illustrative).`}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Devices shipped is computed, not asserted: at each step the engine
        works out which channel can reach the laptop from its power state,
        whether Windows runs, and the network it is on, and counts the steps
        nothing could reach. Out-of-band needs the charger when the host is
        off, and a Wi-Fi network the firmware knows. It does not work over
        the 5G modem.
        {state?.driveLocked !== undefined &&
          " On an encrypted drive, reaching the laptop is not enough: a step that needs the drive also needs its recovery key."}
      </div>
    </div>
  );
}
