import type { Arithmetic, FabricPhase, FabricState } from "../types";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off — racked and cabled",
  boot: "leaves booting",
  pair: "pair forming",
  bond: "bonds forming",
  traffic: "forwarding on both leaves",
  stage: "new image staged",
  reload: "one leaf reloading",
  rejoin: "rejoined, ports held down",
  restore: "ports restored",
  steady: "steady",
  fault: "a link between the leaves fails",
  detect: "heartbeat checked",
  holddown: "secondary holding its ports down",
  split: "split brain",
  drift: "tables drifting apart",
  recover: "interconnect repaired",
};

const LEAF_NAME: Record<string, string> = { "leaf-a": "leaf A", "leaf-b": "leaf B" };

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  return `t+${Math.round(s / 6) / 10} min`;
}

export function FabricCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
  failure = false,
}: {
  state: FabricState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
  // A failure trace: the two links between the leaves are shown.
  failure?: boolean;
}) {
  const bonded = !!state && state.bondsUp + state.bondsDown > 0;
  const servers = arithmetic?.servers ?? 48;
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
        <span>leaves forwarding</span>
        <span>
          {state && state.leavesForwarding.length > 0
            ? state.leavesForwarding.map((l) => LEAF_NAME[l] ?? l).join(" + ")
            : "none"}
        </span>
      </div>
      <div className="stat">
        <span>primary</span>
        <span>
          {state?.leavesClaimingPrimary === 2
            ? "both claim it"
            : state?.primaryLeaf
              ? LEAF_NAME[state.primaryLeaf]
              : "—"}
        </span>
      </div>
      {failure && state && (
        <>
          <div className="stat">
            <span>interconnect</span>
            <span>{state.vltiUp === false ? "down" : "up"}</span>
          </div>
          <div className="stat">
            <span>heartbeat</span>
            <span>{state.heartbeatUp === false ? "down" : "answering"}</span>
          </div>
          <div className="stat">
            <span>tables in step</span>
            <span>{state.pairConsistent === false ? "no" : "yes"}</span>
          </div>
        </>
      )}
      <div className="stat">
        <span>OS versions in the pair</span>
        <span>{state ? state.versionsInDomain : 0}</span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{n(servers)} servers</th>
            <th>this pair</th>
            <th>one switch</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>bonds down</td>
            <td className="cmp-ours">{bonded ? n(state!.bondsDown) : "—"}</td>
            <td>{bonded ? n(state!.singleSwitchServersDown) : "—"}</td>
          </tr>
          <tr>
            <td>bonds up</td>
            <td className="cmp-ours">{bonded ? n(state!.bondsUp) : "—"}</td>
            <td>{bonded ? n(servers - state!.singleSwitchServersDown) : "—"}</td>
          </tr>
          <tr>
            <td>members per bond</td>
            <td className="cmp-ours">{bonded ? `${state!.bondMembersUp} of 2` : "—"}</td>
            <td>{bonded ? (state!.singleSwitchServersDown ? "0 of 1" : "1 of 1") : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>capacity</span>
        <span>{state ? `${state.capacityPercent}%` : "0%"}</span>
      </div>
      <div className="stat">
        <span>server-facing</span>
        <span>{state ? `${n(state.serverFacingGbps)} Gb/s` : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>uplinks to spines</span>
        <span>{state ? `${n(state.uplinkGbps)} Gb/s` : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Members per bond = leaves forwarding. Capacity per leaf:{" "}
          {arithmetic.serverPorts} × {arithmetic.serverPortGbps} Gb/s down,{" "}
          {arithmetic.spineUplinkPorts} × {arithmetic.uplinkPortGbps} Gb/s up
          ({arithmetic.oversubscription}:1), with{" "}
          {arithmetic.interconnectPorts} of the {arithmetic.uplinkPorts} 400
          GbE ports on the interconnect.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from which leaves are forwarding, not typed
        in. A bond is down only when it has no member left; the "one switch"
        column is the same rack with every server on a single top-of-rack
        switch{failure
          ? ", which has no second switch to lose touch with"
          : " that is the one being upgraded"}. Port counts and the{" "}
        {arithmetic ? arithmetic.switchFabricGbps / 1000 : 16} Tb/s fabric are
        Dell's; the {arithmetic?.delayRestoreSeconds ?? 90} s delay-restore
        and {arithmetic?.heartbeatSeconds ?? 30} s heartbeat are OS10
        defaults from Dell's documentation. The split of uplink ports, the
        48-server rack and the other timings are illustrative. No bond down
        does not mean no frame lost: frames in flight on a leaf's links when
        it reloads are lost.
      </div>
    </div>
  );
}
