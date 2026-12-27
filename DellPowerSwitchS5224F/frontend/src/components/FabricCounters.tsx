import type { Arithmetic, FabricPhase, FabricState } from "../types";
import { ROLE_LABEL, ratioText } from "../uplinks";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off, racked and cabled",
  power: "supplies and fans up",
  nos: "network OS booting",
  ports: "ports up, no pair yet",
  vlt: "pair link up",
  serve: "serving",
  stage: "new image staged",
  reload: "one switch reloading",
  rejoin: "rejoined, ports held",
  steady: "steady",
};

const SWITCH_NAME: Record<string, string> = { "switch-a": "switch A", "switch-b": "switch B" };

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  return `t+${Math.round(s / 360) / 10} h`;
}

// "to a spine x2, pair link x2"
function roleSummary(roles: string[]): string {
  const order = ["spine", "vlti", "idle", "off"] as const;
  return order
    .map((r) => [r, roles.filter((x) => x === r).length] as const)
    .filter(([, c]) => c > 0)
    .map(([r, c]) => `${c} ${ROLE_LABEL[r]}`)
    .join(", ");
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
  const connected = !!state && state.switchesForwarding.length > 0;
  const served = !!state && (connected || state.serversDown > 0);
  const servers = state?.servers ?? arithmetic?.servers ?? 24;
  const single = arithmetic?.buildId === "one-switch";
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
        <span>switches forwarding</span>
        <span>
          {state && state.switchesForwarding.length > 0
            ? state.switchesForwarding.map((l) => SWITCH_NAME[l] ?? l).join(" + ")
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>per switch, down / up</span>
        <span>{state && connected ? `${n(state.downGbps)} / ${n(state.uplinkGbps)} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>oversubscription</span>
        <span className="oversub-value">{state && connected ? ratioText(state.oversub) : "—"}</span>
      </div>
      <div className="stat">
        <span>uplink out of the rack</span>
        <span>{state ? `${n(state.rackUplinkGbps)} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>switch A, 100 GbE ports</span>
        <span>{state ? roleSummary(state.uplinkRolesA) : "—"}</span>
      </div>
      {!single && (
        <div className="stat">
          <span>switch B, 100 GbE ports</span>
          <span>{state ? roleSummary(state.uplinkRolesB) : "—"}</span>
        </div>
      )}
      <div className="stat">
        <span>ports up (25G / 100G)</span>
        <span>{state ? `${state.portsUp25} / ${state.portsUp100}` : "—"}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{n(servers)} servers</th>
            <th>{single ? "this switch" : "this pair"}</th>
            {!single && <th>one switch</th>}
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>servers down</td>
            <td className="cmp-ours">{served ? n(state!.serversDown) : "—"}</td>
            {!single && <td>{served ? n(state!.singleSwitchServersDown) : "—"}</td>}
          </tr>
          <tr>
            <td>on two links</td>
            <td className="cmp-ours">{served ? n(state!.serversDualHomed) : "—"}</td>
            {!single && <td>{served ? 0 : "—"}</td>}
          </tr>
          <tr>
            <td>on one link</td>
            <td className="cmp-ours">{served ? n(state!.serversSingleHomed) : "—"}</td>
            {!single && <td>{served ? n(servers - state!.singleSwitchServersDown) : "—"}</td>}
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>each server</span>
        <span>{state ? `${state.serverGbpsAvailable} Gb/s` : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Down = {arithmetic.servers} × {arithmetic.sfp28Gbps} = {arithmetic.downGbps} Gb/s.
          Up = (ports facing the spines) × {arithmetic.qsfp28Gbps}:{" "}
          {arithmetic.uplinkGbpsAlone} alone ({ratioText(arithmetic.oversubAlone)})
          {single
            ? "."
            : `, ${arithmetic.uplinkGbpsPaired} in this build (${ratioText(arithmetic.oversubPaired)}).`}
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from which switches are forwarding and what
        each 100 GbE port is doing, not typed in.
        {single
          ? ""
          : " The one-switch column is the same rack on a single S5224F-ON, the one that reloads."}{" "}
        Port counts are Dell's (comparison page). The rack of 24 servers,
        the upgrade and the timings are illustrative.
      </div>
    </div>
  );
}
