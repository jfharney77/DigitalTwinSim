import type { Arithmetic, SwitchPhase, SwitchState } from "../types";
import { AIRFLOW_NAME, portList } from "../ports";

const PHASE_LABEL: Record<SwitchPhase, string> = {
  off: "off, racked",
  standby: "AC on, fans turning",
  boot: "network OS booting",
  optics: "optics checked",
  links: "links up",
  traffic: "forwarding",
  fanfault: "fan fault",
  psufault: "supply pulled",
  steady: "steady",
};

const n = (x: number) => x.toLocaleString("en-US");

function fmtElapsed(s: number): string {
  if (s < 600) return `t+${s}s`;
  if (s < 7200) return `t+${Math.round(s / 6) / 10} min`;
  return `t+${Math.round(s / 360) / 10} h`;
}

export function SwitchCounters({
  state,
  arithmetic,
  stepIndex,
  stepCount,
}: {
  state: SwitchState | null;
  arithmetic: Arithmetic | null;
  stepIndex: number;
  stepCount: number;
}) {
  const checked = !!state && state.portOptics.some((o) => o.checked);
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
        <span>airflow</span>
        <span className="airflow-value">{state ? AIRFLOW_NAME[state.airflow] : "—"}</span>
      </div>
      <div className="stat">
        <span>feed</span>
        <span>{state ? `${state.lineVoltage.replace("-", " to ")} V` : "—"}</span>
      </div>
      <div className="stat">
        <span>supplies delivering</span>
        <span>
          {state
            ? `${state.suppliesOk} of 2${state.suppliesOk > 0 ? (state.suppliesRedundant ? ", 1+1" : ", no spare") : ""}`
            : "—"}
        </span>
      </div>
      <div className="stat">
        <span>fans turning</span>
        <span>
          {state
            ? `${state.fansOk} of 7${state.switchOn ? (state.coolingWithinRating ? "" : ", outside 6+1") : ""}`
            : "—"}
        </span>
      </div>
      <table className="cmp-table">
        <thead>
          <tr>
            <th>{state ? state.opticsPlugged : 32} optics</th>
            <th>this airflow</th>
            <th>reverse airflow</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>refused</td>
            <td className="cmp-ours">{checked ? n(state!.opticsOverBudget) : "—"}</td>
            <td>{checked ? n(state!.reverseAirflowOverBudget) : "—"}</td>
          </tr>
          <tr>
            <td>ports over 15 W allowed</td>
            <td className="cmp-ours">{state ? state.highPowerPortsAllowed : "—"}</td>
            <td>{state ? 0 : "—"}</td>
          </tr>
        </tbody>
      </table>
      <div className="stat">
        <span>optics powered</span>
        <span className="optics-watts">
          {state ? `${n(state.opticsWatts)} W of ${n(state.opticsAskedWatts)} W plugged` : "—"}
        </span>
      </div>
      <div className="stat">
        <span>ceiling on this airflow</span>
        <span>{state ? `${n(state.opticsCeilingWatts)} W` : "—"}</span>
      </div>
      <div className="stat">
        <span>ports over 15 W in use</span>
        <span>{checked ? `${state!.highPowerPortsUsed} of ${state!.highPowerPortsAllowed}` : "—"}</span>
      </div>
      <div className="stat">
        <span>refused</span>
        <span>{checked ? portList(state!.rejectedOptics) : "—"}</span>
      </div>
      {checked && state!.opticsToConfirm > 0 && (
        <div className="stat">
          <span>to confirm</span>
          <span>{state!.opticsToConfirm} optics (threshold not read)</span>
        </div>
      )}
      <div className="stat">
        <span>links up</span>
        <span>{state ? `${state.linksUp} of 32, ${n(state.linkGbps)} Gb/s` : "—"}</span>
      </div>
      <div className="stat">
        <span>elapsed (illustrative)</span>
        <span>{state ? fmtElapsed(state.elapsedSeconds) : "t+0s"}</span>
      </div>
      {arithmetic && (
        <div className="mini formula">
          Any port: up to {arithmetic.allPortWatts} W. Air in at the ports: up to{" "}
          {arithmetic.highPowerPorts} ports at {arithmetic.highPowerWatts} W.{" "}
          {arithmetic.ceilings.map((c) => `${c.sum} = ${c.opticsWatts} W`).join("; ")}.
        </div>
      )}
      <div className="mini" style={{ marginTop: 8 }}>
        Every count comes from checking each cage's optic against the rule
        for this airflow, not typed in. The reverse-airflow column is the
        same 32 optics in a switch ordered with its fans the other way. The
        two ceilings are Dell's, quoted from the DCI-387 spec and not
        re-read. The optics' classes, the order of events and the timings
        are illustrative.
      </div>
    </div>
  );
}
