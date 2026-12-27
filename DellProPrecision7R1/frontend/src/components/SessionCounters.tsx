import type { SessionPhase, SessionState, SessionStatus } from "../types";

const PHASE_LABEL: Record<SessionPhase, string> = {
  racked: "racked, powered off",
  wake: "woken out of band",
  boot: "booting",
  connect: "user connecting",
  load: "loading the project",
  interact: "interactive work",
  render: "the long GPU job",
  drop: "link down — view lost, job running",
  resume: "link back — session resumed",
  finish: "job finished",
  signout: "signed out",
};

const STATUS_LABEL: Record<SessionStatus, string> = {
  none: "no session",
  active: "active",
  disconnected: "disconnected, still reserved",
};

function fmtGb(gb: number): string {
  return `${gb.toFixed(0)} GB`;
}

function fmtW(w: number): string {
  return `${w.toFixed(0)} W`;
}

export function SessionCounters({
  state,
  stepIndex,
  stepCount,
  psuWatts,
}: {
  state: SessionState | null;
  stepIndex: number;
  stepCount: number;
  psuWatts: number;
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
        <span>project data at the desk</span>
        <span className="hero">
          {state ? fmtGb(state.projectDataAtDeskGb) : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>workstation watts at the desk</span>
        <span className="hero">
          {state ? fmtW(state.workstationWattsAtDesk) : "0 W"}
        </span>
      </div>
      <div className="stat">
        <span>project data in the rack</span>
        <span className="hero">
          {state ? fmtGb(state.projectDataInRackGb) : "0 GB"}
        </span>
      </div>
      <div className="stat">
        <span>watts in the rack</span>
        <span className="hero">{state ? fmtW(state.rackWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>one supply can deliver</span>
        <span>{fmtW(psuWatts)}</span>
      </div>
      <div className="stat">
        <span>GPU load · rack fans</span>
        <span>
          {state ? `${state.gpuLoadPercent}% · ${state.fanPercent}%` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>long job</span>
        <span>{state ? `${state.jobProgressPercent}%` : "—"}</span>
      </div>
      <div className="stat">
        <span>users on the workstation</span>
        <span>{state ? state.usersOnHost : 0}</span>
      </div>
      <div className="stat">
        <span>session</span>
        <span className="cluster">
          {state ? STATUS_LABEL[state.sessionStatus] : "—"}
        </span>
      </div>
      <div className="stat">
        <span>workstation · link</span>
        <span>
          {state
            ? `${state.hostPowered ? "on" : "off"} · ${state.linkUp ? "up" : "down"}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>pixels down</span>
        <span>{state ? `${state.pixelsDownMbps.toFixed(0)} Mbit/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>input up</span>
        <span>{state ? `${state.inputUpKbps.toFixed(0)} kbit/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>round trip, movement to pixel</span>
        <span>{state && state.roundTripMs > 0 ? `${state.roundTripMs} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>interaction paused by the link</span>
        <span className="hero">
          {state ? `${state.interactivePausedSeconds} s` : "0 s"}
        </span>
      </div>
      <div className="stat">
        <span>frame held in the desk client</span>
        <span>{state ? `${state.deskFrameMb.toFixed(1)} MB` : "0.0 MB"}</span>
      </div>
      {state && (
        <div className="mini runtime-sum">
          At the desk: {fmtGb(state.projectDataAtDeskGb)} and{" "}
          {fmtW(state.workstationWattsAtDesk)} · in the rack:{" "}
          {fmtGb(state.projectDataInRackGb)} and {fmtW(state.rackWatts)}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        The two desk counters read zero on every step, and both are
        computed. A data ledger routes each gigabyte the session places,
        and a power ledger places each watt by where its component is
        drawn on the map; all of it lands in the rack. The frame in the
        desk client is volatile and is not project data, and the client's
        own few watts are not modelled. Interaction paused is the counter
        that is allowed to move: it is the cost of needing the network.
        The 800 W supply and the 300 W graphics card are Dell's figures.
        Dell names no remote-display protocol and publishes no noise
        figure, so the rates, watts, fan percentages and seconds here are
        illustrative.
      </div>
    </div>
  );
}
