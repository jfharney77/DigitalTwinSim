import type { SessionPhase, SessionState, SessionStatus } from "../types";

const PHASE_LABEL: Record<SessionPhase, string> = {
  off: "powered off",
  boot: "verified boot",
  checkin: "check-in to WMS",
  signin: "sign-in through the broker",
  connect: "display protocol connecting",
  work: "working in the session",
  drop: "link down — work paused",
  resume: "link back — session resumed",
  powerloss: "power cut",
  empty: "afterwards",
  invite: "joining a meeting",
  call: "on a call",
  end: "call over",
};

const STATUS_LABEL: Record<SessionStatus, string> = {
  none: "no session yet",
  active: "active",
  disconnected: "disconnected, still running",
};

function fmtMb(mb: number): string {
  return `${mb.toFixed(1)} MB`;
}

export function SessionCounters({
  state,
  stepIndex,
  stepCount,
  deviceConfigKb,
}: {
  state: SessionState | null;
  stepIndex: number;
  stepCount: number;
  deviceConfigKb: number;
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
        <span>user data on device</span>
        <span className="hero">
          {state ? fmtMb(state.userDataOnDeviceMb) : "0.0 MB"}
        </span>
      </div>
      <div className="stat">
        <span>session data in the datacentre</span>
        <span className="hero">{state ? fmtMb(state.sessionDataMb) : "0.0 MB"}</span>
      </div>
      <div className="stat">
        <span>files saved</span>
        <span>{state ? state.filesSaved : 0}</span>
      </div>
      <div className="stat">
        <span>unsaved keystrokes held in the session</span>
        <span>{state ? state.unsavedKeystrokesHeld.toLocaleString("en-US") : 0}</span>
      </div>
      <div className="stat">
        <span>desktop session</span>
        <span className="cluster">
          {state ? STATUS_LABEL[state.sessionStatus] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>device · link</span>
        <span>
          {state
            ? `${state.devicePowered ? "on" : "off"} · ${state.linkUp ? "up" : "down"}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>pixels down</span>
        <span>{state ? `${state.pixelsDownMbps.toFixed(1)} Mbit/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>input up</span>
        <span>{state ? `${state.inputUpKbps.toFixed(0)} kbit/s` : "—"}</span>
      </div>
      {state?.linkMbps !== undefined && (
        <>
          <div className="stat">
            <span>camera up, compressed</span>
            <span>{state.cameraUplinkMbps?.toFixed(1)} Mbit/s</span>
          </div>
          <div className="stat">
            <span>call video from the meeting service</span>
            <span>{state.mediaDownMbps?.toFixed(1)} Mbit/s</span>
          </div>
          <div className="stat">
            <span>whole link, both directions</span>
            <span className="hero">{state.linkMbps.toFixed(1)} Mbit/s</span>
          </div>
          <div className="stat">
            <span>desktop cores on the call</span>
            <span>{state.desktopCpuCores?.toFixed(1)}</span>
          </div>
          <div className="stat">
            <span>thin client processor</span>
            <span>{state.endpointCpuPct?.toFixed(0)} %</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>round trip, key to pixel</span>
        <span>{state && state.roundTripMs > 0 ? `${state.roundTripMs} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>work paused by the link</span>
        <span className="hero">{state ? `${state.workPausedSeconds} s` : "0 s"}</span>
      </div>
      <div className="stat">
        <span>frame held in device memory</span>
        <span>{state ? fmtMb(state.framesInRamMb) : "0.0 MB"}</span>
      </div>
      <div className="stat">
        <span>policy and certificates on device</span>
        <span>{deviceConfigKb} KB</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          Kept on the desk: {fmtMb(state.userDataOnDeviceMb)} · kept in the
          datacentre: {fmtMb(state.sessionDataMb)} in {state.filesSaved}{" "}
          saved file{state.filesSaved === 1 ? "" : "s"} and the session's
          own storage
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        User data on device reads zero on every step. It is computed, not
        fixed: each step's writes are routed by a ledger, and all of them
        route to the far side of the link. The frame in device memory is
        volatile and disappears with the power. Work paused is the counter
        that is allowed to move: it is the cost of needing the network. That
        ThinOS keeps no local files or user data is Dell's design claim; the
        megabytes, rates and seconds here are illustrative.
      </div>
    </div>
  );
}
