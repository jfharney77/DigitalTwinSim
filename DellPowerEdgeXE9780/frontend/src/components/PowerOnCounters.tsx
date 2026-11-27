import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off, racked and cabled",
  standby: "standby, iDRAC awake",
  post: "host POST",
  airflow: "GPU fans proving airflow",
  gpuinit: "GPU tray waking, HBM training",
  nvlink: "NVLink domain up",
  ports: "on-board ports training",
  ready: "accepting jobs",
};

function fmtWatts(w: number): string {
  return w >= 10_000 ? `${Math.round(w / 100) / 10} kW` : `${w.toLocaleString("en-US")} W`;
}

export function PowerOnCounters({
  state,
  stepIndex,
  stepCount,
}: {
  state: PowerOnState | null;
  stepIndex: number;
  stepCount: number;
}) {
  const fanShare =
    state && state.powerWatts > 0
      ? Math.round((100 * state.fanWatts) / state.powerWatts)
      : 0;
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
        <span>PCIe slots used for GPU networking</span>
        <span style={{ whiteSpace: "nowrap" }}>
          {state ? state.pcieSlotsUsedForGpuNetworking : 0} of 4
        </span>
      </div>
      <div className="stat">
        <span>GPU fabric ports up (on the GPU board)</span>
        <span style={{ whiteSpace: "nowrap" }}>
          {state ? `${state.gpuFabricPortsUp} of 8` : "0 of 8"}
        </span>
      </div>
      <div className="stat">
        <span>GPUs in the NVLink domain</span>
        <span>{state ? `${state.gpusInDomain} / 8` : "0 / 8"}</span>
      </div>
      <div className="stat">
        <span>HBM online</span>
        <span>{state ? `${state.hbmGbOnline.toLocaleString("en-US")} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>server power</span>
        <span>{state ? fmtWatts(state.powerWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>of which fans</span>
        <span>
          {state ? `${fmtWatts(state.fanWatts)} (${fanShare}%)` : "0 W"}
        </span>
      </div>
      <div className="stat">
        <span>fan speed</span>
        <span>{state ? `${state.fanPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        The slot counter is computed from the map: it follows each GPU to its
        port and counts the PCIe card slots on the way, and there are none.
        The counts of GPUs, ports, slots and fans, and 270 GB per GPU, are
        Dell&apos;s figures. Server power, fan power, fan speed and timings
        are illustrative values meant to show shape and order of magnitude;
        Dell does not publish fan power.
      </div>
    </div>
  );
}
