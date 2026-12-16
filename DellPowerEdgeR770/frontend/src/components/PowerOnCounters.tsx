import type { PowerOnPhase, RepairPhase, TraceState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase | RepairPhase, string> = {
  fault: "a board has failed",
  "standby-only": "standby power only",
  pull: "board coming out",
  fit: "replacement going in",
  restore: "Easy Restore",
  off: "off — no AC",
  standby: "standby power only",
  scm: "iDRAC10 booting",
  verify: "verifying host firmware",
  inventory: "identifying modules",
  poweron: "main rails up",
  post: "POST",
  boot: "booting from BOSS",
  os: "operating system up",
};

export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: TraceState | null;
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
        <span>unverified host watts</span>
        <span>{state ? `${state.unverifiedHostWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>host firmware</span>
        <span>
          {state ? (state.firmwareVerified ? "verified" : "not yet verified") : "—"}
        </span>
      </div>
      <div className="stat">
        <span>DC-SCM (standby rail)</span>
        <span>{state ? `${state.scmWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>host module (main rails)</span>
        <span>{state ? `${state.hostWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>fans, drives, cards</span>
        <span>{state ? `${state.peripheralWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>server total</span>
        <span>{state ? `${state.powerWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>modules identified</span>
        <span>{state ? `${state.modulesIdentified} / 15` : "0 / 15"}</span>
      </div>
      <div className="stat">
        <span>fans</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Watts are a ledger by module: the three lines sum to the total on
        every step. Unverified host watts is what the processor board draws
        while its firmware has not been checked; it is computed from the
        ledger and reads zero throughout. Every wattage and timing here is
        illustrative, chosen to show order and scale, not measured on a
        server. Dell documents the parts; the step order is this
        twin&apos;s reading.
      </div>
    </div>
  );
}
