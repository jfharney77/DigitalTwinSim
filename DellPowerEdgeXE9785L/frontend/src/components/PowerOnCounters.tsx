import type { PowerOnPhase, PowerOnState } from "../types";

const PHASE_LABEL: Record<PowerOnPhase, string> = {
  off: "off — racked, blind-mated",
  coolant: "coolant flowing",
  power: "busbar up, iDRAC awake",
  post: "host POST",
  gpuinit: "GPUs waking, HBM training",
  mesh: "Infinity Fabric mesh up",
  fabric: "NICs training",
  ready: "accepting jobs",
};

function fmtWatts(w: number): string {
  return w >= 10_000 ? `${Math.round(w / 100) / 10} kW` : `${w} W`;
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
        <span>node power</span>
        <span>{state ? fmtWatts(state.powerWatts) : "0 W"}</span>
      </div>
      <div className="stat">
        <span>coolant flow</span>
        <span>{state ? `${state.coolantLpm} L/min` : "0 L/min"}</span>
      </div>
      <div className="stat">
        <span>HBM online</span>
        <span>{state ? `${state.hbmGbOnline.toLocaleString("en-US")} GB` : "0 GB"}</span>
      </div>
      <div className="stat">
        <span>Infinity Fabric links</span>
        <span>{state ? `${state.linksTrained} / 28` : "0 / 28"}</span>
      </div>
      <div className="stat">
        <span>switch hops between GPUs</span>
        <span>{state ? state.switchHops : 0}</span>
      </div>
      <div className="stat">
        <span>one pair / one GPU</span>
        <span>
          {state && state.linksTrained > 0
            ? `${state.pairGbps} / ${state.gpuFabricGbps} GB/s`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>NICs on the fabric</span>
        <span>{state ? `${state.nicsUp} / 8` : "0 / 8"}</span>
      </div>
      <div className="stat">
        <span>elapsed (typical)</span>
        <span>{state ? `t+${state.elapsedSeconds}s` : "t+0s"}</span>
      </div>
      <div className="mini" style={{ marginTop: 8 }}>
        Watts are the whole node. The link and bandwidth figures are AMD's:
        seven 153.6 GB/s links per GPU, one to each peer, 28 in all, with no
        switch between any two GPUs. A pair talking alone gets one link, a
        seventh of the GPU's total; the whole 1,075.2 GB/s is used when every
        GPU talks to every other. Power, flow and timings are typical values
        meant to show shape and order of magnitude, not a measurement of
        your node.
      </div>
    </div>
  );
}
