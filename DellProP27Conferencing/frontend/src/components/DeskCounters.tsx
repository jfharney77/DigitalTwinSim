import { TraceHeroCounters } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
import type { DeskPhase, DeskState } from "../types";
import { SOURCE_COLOR } from "./DeskView";

const PHASE_LABEL: Record<DeskPhase, string> = {
  off: "standby, laptop not plugged in",
  plug: "laptop plugged in",
  enumerate: "devices appear on the laptop",
  join: "call joined",
  shutter: "shutter closed, then opened",
  kvm: "switched to the desktop",
  return: "switched back",
  end: "call ended",
};

const HOST_LABEL: Record<string, string> = {
  laptop: "Laptop",
  desktop: "Desktop",
  none: "nobody",
};

const DEVICE_LABEL: Record<string, string> = {
  hub: "USB hub",
  camera: "Camera",
  microphones: "Microphones",
  speakers: "Speakers",
  ethernet: "Ethernet",
};

const LINK_LABEL: Record<string, string> = {
  "usb-c": "USB-C, one cable",
  "hdmi+usb-b": "HDMI + USB-B, two cables",
};

function w(n: number): string {
  return `${Number.isInteger(n) ? n : n.toFixed(n < 10 ? 2 : 1)} W`;
}

function cameraText(state: DeskState): string {
  if (state.shutterClosed) return "shutter closed, no image";
  if (!state.cameraInUse) return "not in use, no image";
  return state.cameraImage ? "in use, sending an image" : "in use, no image";
}

function yesNo(v: boolean): string {
  return v ? "yes" : "no";
}

export function DeskCounters({
  state,
  stepIndex,
  stepCount,
  devices,
  maxWallWatts,
  operatingWatts,
  viz,
  trace,
}: {
  state: DeskState | null;
  stepIndex: number;
  stepCount: number;
  devices: string[];
  maxWallWatts: number;
  operatingWatts: number;
  viz: Viz | null;
  trace: DeskState[];
}) {
  return (
    <>
      <div className="an-panel">
        <h2>Telemetry</h2>
        <TraceHeroCounters specs={viz?.heroCounters} trace={trace} cursor={stepIndex} />
        <div className="stat">
          <span>phase</span>
          <span>{state ? PHASE_LABEL[state.phase] : "—"}</span>
        </div>
        <div className="stat">
          <span>step</span>
          <span>{stepCount > 0 ? `${stepIndex + 1} / ${stepCount}` : "—"}</span>
        </div>
        <div className="stat">
          <span>picture on the panel from</span>
          <span>{state ? HOST_LABEL[state.videoHost] : "—"}</span>
        </div>
        <div className="stat">
          <span>hub and its devices belong to</span>
          <span className="hero">{state ? HOST_LABEL[state.usbHost] : "—"}</span>
        </div>
        <div className="stat">
          <span>camera</span>
          <span>{state ? cameraText(state) : "—"}</span>
        </div>
        <div className="stat">
          <span>call on the laptop</span>
          <span>
            {state
              ? state.callActive
                ? "in progress"
                : state.callState === "dropped" || state.callState === "reconnecting"
                  ? state.callState
                  : "not running"
              : "—"}
          </span>
        </div>
        {state?.networkPath && (
          <div className="stat">
            <span>laptop's network</span>
            <span>
              {state.networkPath === "monitor-ethernet" ? "monitor's Ethernet port" : "none"}
            </span>
          </div>
        )}
        {state?.callDropReason && (
          <div className="mini ledger-sum">Call down: {state.callDropReason}.</div>
        )}
        <div className="stat">
          <span>monitor devices the call is using</span>
          <span className="hero">{state ? `${state.callDevices} of 3` : "—"}</span>
        </div>
        {state?.callActive && (
          <div className="mini ledger-sum">
            Call has: camera {yesNo(state.callCamera)} · microphones{" "}
            {yesNo(state.callMicrophones)} · speakers {yesNo(state.callSpeakers)}
            {state.reselectPending > 0
              ? ` · ${state.reselectPending} back on the laptop, waiting to be reselected`
              : ""}
          </div>
        )}
        <div className="stat">
          <span>with a webcam and headset on the laptop itself</span>
          <span>{state ? `${state.cfCallDevices} of 3` : "—"}</span>
        </div>
        <div className="stat">
          <span>devices the call has lost so far</span>
          <span>{state ? state.callDevicesLost : 0}</span>
        </div>
        <div className="stat">
          <span>power contract (USB-C upstream only)</span>
          <span>{state ? w(state.pdContractWatts) : "0 W"}</span>
        </div>
        <div className="stat">
          <span>wall supplies</span>
          <span>{state ? `${w(state.wallWatts)} of ${maxWallWatts}` : "—"}</span>
        </div>
        {state && (
          <div className="mini ledger-sum">
            Power: {w(state.monitorWatts)} monitor + {w(state.pdWattsToLaptop)} laptop +{" "}
            {w(state.downstreamWatts)} ports = {w(state.wallWatts)} from the wall
          </div>
        )}
        <div className="mini" style={{ marginTop: 8 }}>
          The split counter reads zero on every step: the camera, the
          microphones, the speakers and the network port move together or
          not at all. The 90 W contract, the {operatingWatts} W operating
          figure and the {maxWallWatts} W maximum are Dell's figures; the
          watts drawn on each step and the timings are illustrative.
        </div>
      </div>
      {state && (
        <div className="an-panel">
          <h2>Where each device is</h2>
          <table className="contract-table">
            <thead>
              <tr>
                <th>Device</th>
                <th>Enumerated on</th>
              </tr>
            </thead>
            <tbody>
              {devices.map((d) => {
                const host = state.devicesOn[d];
                return (
                  <tr key={d}>
                    <td>{DEVICE_LABEL[d] ?? d}</td>
                    <td>
                      {host ? (
                        <span
                          className="tw-swatch"
                          style={{ ["--tw-swatch" as string]: SOURCE_COLOR[host] }}
                        >
                          {HOST_LABEL[host]}
                        </span>
                      ) : (
                        "no computer"
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <table className="contract-table" style={{ marginTop: 10 }}>
            <thead>
              <tr>
                <th>Computer</th>
                <th>Has</th>
              </tr>
            </thead>
            <tbody>
              {state.hosts.map((h) => (
                <tr key={h.id}>
                  <td>
                    <span
                      className="tw-swatch"
                      style={{ ["--tw-swatch" as string]: SOURCE_COLOR[h.id] }}
                    >
                      {h.label}
                    </span>
                    <span className="contract-terms">
                      {h.connected ? LINK_LABEL[h.link] ?? h.link : "not plugged in"}
                    </span>
                  </td>
                  <td>
                    {h.hasVideo ? "the panel" : "no picture"} ·{" "}
                    {h.hasUsb ? `${h.devices.length} devices` : "no devices"}
                    <span className="contract-terms">
                      {h.inCall ? "in the call" : "not in a call"} ·{" "}
                      {h.chargeWatts > 0 ? `charging ${w(h.chargeWatts)}` : "not charged"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mini" style={{ marginTop: 8 }}>
            A device is listed under the computer that can see it. Only the
            laptop on USB-C is charged by the monitor, and charging does not
            follow the switch.
          </div>
        </div>
      )}
    </>
  );
}
