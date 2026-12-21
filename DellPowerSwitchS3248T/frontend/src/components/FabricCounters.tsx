import type { Arithmetic, FabricPhase, FabricState } from "../types";
import { fmtPct } from "../ports";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off, racked and cabled",
  power: "one supply, booting",
  redundant: "two supplies",
  endpoints: "copper ports linked",
  uplinks: "uplinks up, in service",
  "fabric-down": "data fabric down in one rack",
  "supply-pull": "one supply pulled",
  "port-fail": "a copper port failed",
  steady: "steady",
};

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  return `t+${Math.round(s / 360) / 10} h`;
}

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
  const inService = !!state && state.endpointsReachable > 0;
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
        <span>endpoints reachable</span>
        <span className="reachable-value">
          {state ? `${state.endpointsReachable} of ${state.endpointsTotal}` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>endpoints linked</span>
        <span>{state ? `${state.endpointsLinked} of ${state.endpointsTotal}` : "—"}</span>
      </div>
      <div className="stat">
        <span>copper ports free</span>
        <span className="ports-free-value">{state ? `${state.portsFree} of 48` : "—"}</span>
      </div>
      <div className="stat">
        <span>copper ports failed</span>
        <span>{state ? state.portsFailed : "—"}</span>
      </div>
      <div className="stat">
        <span>uplinks up</span>
        <span>{state ? `${state.uplinksUp} of 2` : "—"}</span>
      </div>
      <div className="stat">
        <span>copper linked / uplink</span>
        <span>{state ? `${state.linkedGbps} / ${state.uplinkGbps} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>supplies on</span>
        <span>{state ? `${state.suppliesOn} of 2` : "—"}</span>
      </div>
      <div className="stat">
        <span>each supply, at most</span>
        <span className="supply-load-value">
          {state && state.suppliesOn > 0 ? fmtPct(state.supplyLoadPct) : "—"}
        </span>
      </div>
      <div className="stat">
        <span>data fabric</span>
        <span>{state ? (state.fabricDown ? "down in rack 2" : "forwarding") : "—"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{state ? state.idracsTotal : 24} iDRACs</th>
            <th>this switch</th>
            <th>over the data fabric</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>reachable</td>
            <td className="cmp-ours">{inService ? state!.idracsReachable : "—"}</td>
            <td>{inService ? state!.idracsTotal - state!.inBandIdracsCutOff : "—"}</td>
          </tr>
          <tr>
            <td>cut off</td>
            <td className="cmp-ours">{inService ? state!.idracsCutOff : "—"}</td>
            <td>{inService ? state!.inBandIdracsCutOff : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Ports = {arithmetic.racks} racks × {arithmetic.endpointsPerRack} = {arithmetic.portsUsed} of{" "}
          {arithmetic.copperPorts}. Supply load = {arithmetic.maxWatts} W / {arithmetic.psuWatts} W ={" "}
          {fmtPct(arithmetic.loadPctOneSupply)} on one supply.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from what is powered, linked and failed, not
        typed in. The right-hand column is the same row with iDRACs reached
        through the servers' data ports. Port counts, {arithmetic?.maxWatts ?? 212} W
        and the 550 W supplies are Dell's (product page); the load is that
        maximum, not a measurement. The racks, the faults and the timings are
        illustrative.
      </div>
    </div>
  );
}
