import type { Arithmetic, FabricPhase, FabricState } from "../types";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off, two spines racked",
  cable: "16 leaves cabled",
  routes: "routing up",
  serve: "in service",
  reload: "one of two spines reloading",
  rejoin: "both spines back",
  grow: "four spines, re-cabled",
  fill: "32 leaves",
  fail: "one of four spines failed",
  steady: "steady",
};

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  if (s < 172800) return `t+${Math.round(s / 360) / 10} h`;
  return `t+${Math.round(s / 8640) / 10} days`;
}

const n = (x: number) => x.toLocaleString("en-US");

export function FabricCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: FabricState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const routed = !!state && state.linksUp > 0;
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
        <span>spines forwarding</span>
        <span className="spines-up-value">{state ? `${state.spinesUp} of ${state.spines}` : "—"}</span>
      </div>
      <div className="stat">
        <span>leaves</span>
        <span>{state ? `${state.leaves} (${state.leafPairs} pairs)` : "—"}</span>
      </div>
      <div className="stat">
        <span>ports used on each spine</span>
        <span className="spine-ports-value">{state ? `${state.spinePortsUsed} of 32` : "—"}</span>
      </div>
      <div className="stat">
        <span>links per leaf per spine</span>
        <span>{state ? state.linksPerLeafPerSpine : "—"}</span>
      </div>
      <div className="stat">
        <span>server ports</span>
        <span>{state ? n(state.serverPorts) : "—"}</span>
      </div>
      <div className="stat">
        <span>one leaf, down / up</span>
        <span>{routed ? `${n(state!.leafDownGbps)} / ${state!.leafUplinkGbps} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>one leaf's ratio</span>
        <span className="leaf-ratio-value">{routed ? state!.leafRatio : "—"}</span>
      </div>
      <div className="stat">
        <span>uplinks a server can leave on</span>
        <span>{routed ? state!.pathsPerServer : "—"}</span>
      </div>
      <div className="stat">
        <span>spine layer, typical draw</span>
        <span>{state ? `${n(state.spineWatts)} W` : "—"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>Server ports</th>
            <th>this row</th>
            <th>a single spine</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>cut off</td>
            <td className="cmp-ours">{state ? state.serverPortsCutOff : "—"}</td>
            <td>{state ? n(state.oneSpineServerPortsCutOff) : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Leaves = {arithmetic.spinePorts} ports / links per leaf per spine. Leaf ratio ={" "}
          {arithmetic.leafServerPorts} × {arithmetic.leafServerGbps} / (links up × {arithmetic.portGbps}).
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from which spines are forwarding and how the
        leaves are cabled, not typed in. The right-hand column is the same
        row built on one spine. The 32 ports are Dell's (comparison page).
        The leaf, the events and the timings are illustrative. The draw is{" "}
        {arithmetic?.typicalWatts ?? 360} W a spine, quoted from Dell's spec
        sheet and not re-read; it is not a measurement.
      </div>
    </div>
  );
}
