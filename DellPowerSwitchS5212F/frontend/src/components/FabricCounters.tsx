import type { Arithmetic, FabricPhase, FabricState } from "../types";

const PHASE_LABEL: Record<FabricPhase, string> = {
  off: "off — racked in the tray",
  power: "supplies and fans up",
  nos: "network OS booting",
  ports: "ports up, one switch alone",
  vlt: "pair link up",
  serve: "serving, dual-homed",
  burst: "incast burst",
  fail: "fan fault on switch B",
  "serve-degraded": "switch A alone",
  replace: "switch B replaced",
  steady: "steady",
};

const SWITCH_NAME: Record<string, string> = { "switch-a": "switch A", "switch-b": "switch B" };

const n = (x: number) => x.toLocaleString("en-US");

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
  const connected = !!state && state.switchesForwarding.length > 0;
  const servers = arithmetic?.servers ?? 12;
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
        <span>ports up (25G / 100G)</span>
        <span>{state ? `${state.portsUp25} / ${state.portsUp100}` : "—"}</span>
      </div>
      <div className="stat">
        <span>per switch, down / up</span>
        <span>{state && connected ? `${n(state.downGbps)} / ${n(state.upGbps)} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>oversubscription</span>
        <span>{state && connected ? `${state.oversubscription}:1` : "—"}</span>
      </div>
      <div className="stat">
        <span>pair-link ports per switch</span>
        <span>{state ? state.vltLinkPorts : 0}</span>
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
            <td>servers down</td>
            <td className="cmp-ours">{connected ? n(state!.serversDown) : "—"}</td>
            <td>{connected ? n(state!.singleSwitchServersDown) : "—"}</td>
          </tr>
          <tr>
            <td>on two links</td>
            <td className="cmp-ours">{connected ? n(state!.serversDualHomed) : "—"}</td>
            <td>{connected ? 0 : "—"}</td>
          </tr>
          <tr>
            <td>on one link</td>
            <td className="cmp-ours">{connected ? n(state!.serversSingleHomed) : "—"}</td>
            <td>{connected ? n(servers - state!.singleSwitchServersDown) : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>each server</span>
        <span>{state ? `${state.serverGbpsEach} Gb/s` : "0 Gb/s"}</span>
      </div>
      <div className="stat">
        <span>buffer in use (switch A)</span>
        <span>{state ? `${state.bufferUsedMb} of ${arithmetic?.bufferMb ?? 32} MB` : "—"}</span>
      </div>
      <div className="stat">
        <span>incast fill time, upper bound</span>
        <span>{state && connected ? `${state.burstAbsorbMs} ms` : "—"}</span>
      </div>
      <div className="stat">
        <span>switch A draw (illustrative)</span>
        <span>{state ? `${state.switchWatts} W` : "0 W"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Down = {arithmetic.sfp28Ports} × {arithmetic.sfp28Gbps} ={" "}
          {arithmetic.downGbps} Gb/s. Up = (3 − pair-link ports) ×{" "}
          {arithmetic.qsfp28Gbps}: {arithmetic.upGbpsAlone} alone ({arithmetic.oversubscriptionAlone}:1),{" "}
          {arithmetic.upGbpsPaired} paired ({arithmetic.oversubscriptionPaired}:1). Incast:{" "}
          {arithmetic.bufferMb} MB × 8 / (({arithmetic.incastSenders} − 1) ×{" "}
          {arithmetic.sfp28Gbps} Gb/s) = {arithmetic.burstAbsorbMs} ms. Every port both
          ways is {n(arithmetic.portCapacityGbps)} Gb/s; Dell publishes{" "}
          {n(arithmetic.publishedCapacityGbps)} Gb/s, and the twin does not pick one.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count is computed from which switches are forwarding, not typed
        in. The "one switch" column is the same room on a single S5212F-ON
        that is the one losing the fan. Port counts, the 32 MB buffer and
        1.08 Tbps are Dell's (comparison page); the watts come from Dell's
        S5200-ON sheet as quoted in the spec, unverified here, and the
        per-load model, the pair-link width, the room and the timings are
        illustrative. The incast time assumes the whole shared buffer serves
        one port, so it is an upper bound.
      </div>
    </div>
  );
}
